"""
AI Models Base Module
Provides abstract classes and utilities for GenAI-powered transitions
"""

import numpy as np
import cv2
from abc import ABC, abstractmethod
from typing import List, Tuple, Optional, Dict, Any
import hashlib
import os
import pickle
from pathlib import Path


class AITransitionModelBase(ABC):
    """
    Abstract base class for AI-powered transition models
    """

    def __init__(self, model_name: str, cache_dir: str = "./ai_cache"):
        """
        Initialize the AI model base

        Args:
            model_name: Name of the model
            cache_dir: Directory for caching generated frames
        """
        self.model_name = model_name
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.device = self._get_device()

    def _get_device(self) -> str:
        """
        Detect and return the best available device (GPU/CPU)
        """
        try:
            import torch
            if torch.cuda.is_available():
                return "cuda"
            elif torch.backends.mps.is_available():
                return "mps"  # Apple Metal
        except ImportError:
            pass
        return "cpu"

    @abstractmethod
    def generate_transition_frames(self,
                                   frame_start: np.ndarray,
                                   frame_end: np.ndarray,
                                   duration_frames: int,
                                   **kwargs) -> List[np.ndarray]:
        """
        Generate transition frames between start and end frames

        Args:
            frame_start: Starting frame (BGR numpy array)
            frame_end: Ending frame (BGR numpy array)
            duration_frames: Number of frames to generate
            **kwargs: Additional model-specific parameters

        Returns:
            List of generated frames
        """
        pass

    @abstractmethod
    def load_model(self, model_path: Optional[str] = None):
        """
        Load the AI model

        Args:
            model_path: Optional path to model weights
        """
        pass

    def get_cache_key(self, frame_start: np.ndarray, frame_end: np.ndarray,
                      duration_frames: int, **kwargs) -> str:
        """
        Generate a unique cache key for the transition

        Args:
            frame_start: Starting frame
            frame_end: Ending frame
            duration_frames: Number of frames
            **kwargs: Additional parameters

        Returns:
            Unique hash key for caching
        """
        # Create a hash from frame data and parameters
        hasher = hashlib.md5()
        hasher.update(frame_start.tobytes())
        hasher.update(frame_end.tobytes())
        hasher.update(str(duration_frames).encode())
        hasher.update(str(sorted(kwargs.items())).encode())
        return hasher.hexdigest()

    def load_from_cache(self, cache_key: str) -> Optional[List[np.ndarray]]:
        """
        Load cached transition frames if available

        Args:
            cache_key: Unique cache identifier

        Returns:
            List of frames if cached, None otherwise
        """
        cache_path = self.cache_dir / f"{cache_key}.pkl"
        if cache_path.exists():
            try:
                with open(cache_path, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                print(f"Cache load failed: {e}")
        return None

    def save_to_cache(self, cache_key: str, frames: List[np.ndarray]):
        """
        Save generated frames to cache

        Args:
            cache_key: Unique cache identifier
            frames: List of frames to cache
        """
        cache_path = self.cache_dir / f"{cache_key}.pkl"
        try:
            with open(cache_path, 'wb') as f:
                pickle.dump(frames, f)
        except Exception as e:
            print(f"Cache save failed: {e}")

    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Preprocess frame for model input

        Args:
            frame: Input frame (BGR)

        Returns:
            Preprocessed frame
        """
        # Default preprocessing (can be overridden)
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    def postprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Postprocess model output to BGR frame

        Args:
            frame: Model output frame

        Returns:
            BGR frame
        """
        # Default postprocessing (can be overridden)
        if frame.dtype != np.uint8:
            frame = (frame * 255).clip(0, 255).astype(np.uint8)
        if len(frame.shape) == 3 and frame.shape[2] == 3:
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        return frame


class DiffusionTransitionModel(AITransitionModelBase):
    """
    Diffusion model for semantic morphing transitions
    """

    def __init__(self, cache_dir: str = "./ai_cache"):
        super().__init__("diffusion", cache_dir)
        self.model = None
        self.scheduler = None
        self.vae = None

    def load_model(self, model_path: Optional[str] = None):
        """
        Load diffusion model components
        """
        try:
            import torch
            from diffusers import StableDiffusionPipeline, DDIMScheduler

            model_id = model_path or "stabilityai/stable-diffusion-2-1"

            # Load model with appropriate device
            self.pipeline = StableDiffusionPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.float16 if self.device != "cpu" else torch.float32
            )

            if self.device != "cpu":
                self.pipeline = self.pipeline.to(self.device)

            # Configure scheduler for deterministic generation
            self.pipeline.scheduler = DDIMScheduler.from_config(
                self.pipeline.scheduler.config
            )

            print(f"Loaded diffusion model on {self.device}")

        except ImportError:
            print("Diffusers library not installed. Using fallback interpolation.")
            self.pipeline = None

    def generate_transition_frames(self,
                                   frame_start: np.ndarray,
                                   frame_end: np.ndarray,
                                   duration_frames: int,
                                   interpolation_method: str = "slerp",
                                   **kwargs) -> List[np.ndarray]:
        """
        Generate transition using diffusion model or fallback

        Args:
            frame_start: Starting frame
            frame_end: Ending frame
            duration_frames: Number of frames
            interpolation_method: Method for latent interpolation

        Returns:
            List of transition frames
        """
        # Check cache first
        cache_key = self.get_cache_key(frame_start, frame_end, duration_frames, **kwargs)
        cached_frames = self.load_from_cache(cache_key)
        if cached_frames is not None:
            return cached_frames

        # If model not loaded, use fallback
        if self.pipeline is None:
            return self._fallback_interpolation(frame_start, frame_end, duration_frames)

        try:
            import torch
            from PIL import Image

            # Preprocess frames
            h, w = frame_start.shape[:2]
            img_start = Image.fromarray(self.preprocess_frame(frame_start))
            img_end = Image.fromarray(self.preprocess_frame(frame_end))

            # Encode to latent space
            with torch.no_grad():
                # Convert to tensors
                tensor_start = self.pipeline.feature_extractor(img_start, return_tensors="pt").pixel_values
                tensor_end = self.pipeline.feature_extractor(img_end, return_tensors="pt").pixel_values

                if self.device != "cpu":
                    tensor_start = tensor_start.to(self.device)
                    tensor_end = tensor_end.to(self.device)

                # Encode to latents
                latent_start = self.pipeline.vae.encode(tensor_start).latent_dist.sample()
                latent_end = self.pipeline.vae.encode(tensor_end).latent_dist.sample()

            # Interpolate in latent space
            frames = []
            for i in range(duration_frames):
                progress = i / (duration_frames - 1)

                if interpolation_method == "slerp":
                    # Spherical linear interpolation
                    latent = self._slerp(latent_start, latent_end, progress)
                else:
                    # Linear interpolation
                    latent = (1 - progress) * latent_start + progress * latent_end

                # Decode latent to image
                with torch.no_grad():
                    decoded = self.pipeline.vae.decode(latent).sample
                    image = self.pipeline.image_processor.postprocess(decoded)[0]

                # Convert back to BGR numpy
                frame = np.array(image)
                frame = cv2.resize(frame, (w, h))
                frame = self.postprocess_frame(frame)
                frames.append(frame)

            # Cache the result
            self.save_to_cache(cache_key, frames)
            return frames

        except Exception as e:
            print(f"Diffusion generation failed: {e}. Using fallback.")
            return self._fallback_interpolation(frame_start, frame_end, duration_frames)

    def _slerp(self, start: Any, end: Any, progress: float) -> Any:
        """
        Spherical linear interpolation in latent space
        """
        import torch

        # Flatten tensors
        start_flat = start.flatten()
        end_flat = end.flatten()

        # Compute angle between vectors
        dot = torch.dot(start_flat, end_flat)
        dot = torch.clamp(dot, -1.0, 1.0)
        theta = torch.acos(dot)

        # SLERP formula
        if theta < 0.001:
            # Linear interpolation for small angles
            return (1 - progress) * start + progress * end

        sin_theta = torch.sin(theta)
        return (torch.sin((1 - progress) * theta) / sin_theta) * start + \
               (torch.sin(progress * theta) / sin_theta) * end

    def _fallback_interpolation(self,
                                frame_start: np.ndarray,
                                frame_end: np.ndarray,
                                duration_frames: int) -> List[np.ndarray]:
        """
        Fallback to simple frame interpolation
        """
        frames = []
        for i in range(duration_frames):
            progress = i / (duration_frames - 1)
            # Simple alpha blend
            frame = cv2.addWeighted(frame_start, 1 - progress, frame_end, progress, 0)
            frames.append(frame)
        return frames


class OpticalFlowTransitionModel(AITransitionModelBase):
    """
    Optical flow based frame interpolation for smooth transitions
    """

    def __init__(self, cache_dir: str = "./ai_cache"):
        super().__init__("optical_flow", cache_dir)
        self.flow_model = None

    def load_model(self, model_path: Optional[str] = None):
        """
        Initialize optical flow model
        """
        # Use OpenCV's optical flow as default
        self.flow_model = "opencv"
        print("Initialized optical flow model")

    def generate_transition_frames(self,
                                   frame_start: np.ndarray,
                                   frame_end: np.ndarray,
                                   duration_frames: int,
                                   **kwargs) -> List[np.ndarray]:
        """
        Generate frames using optical flow interpolation
        """
        # Check cache
        cache_key = self.get_cache_key(frame_start, frame_end, duration_frames, **kwargs)
        cached_frames = self.load_from_cache(cache_key)
        if cached_frames is not None:
            return cached_frames

        frames = []

        # Convert to grayscale for flow calculation
        gray_start = cv2.cvtColor(frame_start, cv2.COLOR_BGR2GRAY)
        gray_end = cv2.cvtColor(frame_end, cv2.COLOR_BGR2GRAY)

        # Calculate optical flow
        flow = cv2.calcOpticalFlowFarneback(
            gray_start, gray_end, None,
            pyr_scale=0.5, levels=3, winsize=15,
            iterations=3, poly_n=5, poly_sigma=1.2, flags=0
        )

        # Generate intermediate frames
        for i in range(duration_frames):
            progress = i / (duration_frames - 1)

            # Create flow map for current progress
            flow_t = flow * progress

            # Warp frame_start forward
            h, w = frame_start.shape[:2]
            flow_map = np.column_stack((
                flow_t[:, :, 0].ravel(),
                flow_t[:, :, 1].ravel()
            )).reshape(h, w, 2)

            # Apply flow-based warping
            x, y = np.meshgrid(np.arange(w), np.arange(h))
            x_new = (x + flow_map[:, :, 0]).astype(np.float32)
            y_new = (y + flow_map[:, :, 1]).astype(np.float32)

            warped_start = cv2.remap(frame_start, x_new, y_new,
                                     cv2.INTER_LINEAR, cv2.BORDER_REPLICATE)

            # Blend with end frame
            frame = cv2.addWeighted(warped_start, 1 - progress, frame_end, progress, 0)
            frames.append(frame)

        # Cache result
        self.save_to_cache(cache_key, frames)
        return frames


class StyleTransferTransitionModel(AITransitionModelBase):
    """
    Neural style transfer for artistic transitions
    """

    def __init__(self, cache_dir: str = "./ai_cache"):
        super().__init__("style_transfer", cache_dir)
        self.style_model = None

    def load_model(self, model_path: Optional[str] = None):
        """
        Load style transfer model
        """
        try:
            import torch
            import torchvision.models as models

            # Load VGG19 for style transfer
            self.vgg = models.vgg19(pretrained=True).features

            if self.device != "cpu":
                self.vgg = self.vgg.to(self.device)

            # Freeze parameters
            for param in self.vgg.parameters():
                param.requires_grad = False

            print(f"Loaded style transfer model on {self.device}")

        except ImportError:
            print("PyTorch not available. Style transfer disabled.")
            self.vgg = None

    def generate_transition_frames(self,
                                   frame_start: np.ndarray,
                                   frame_end: np.ndarray,
                                   duration_frames: int,
                                   style_strength: float = 1.0,
                                   **kwargs) -> List[np.ndarray]:
        """
        Generate style transfer transition
        """
        # For now, return simple blend
        # Full implementation would apply progressive style transfer
        frames = []
        for i in range(duration_frames):
            progress = i / (duration_frames - 1)
            frame = cv2.addWeighted(frame_start, 1 - progress, frame_end, progress, 0)
            frames.append(frame)
        return frames


# Model registry for easy access
MODEL_REGISTRY = {
    'diffusion': DiffusionTransitionModel,
    'optical_flow': OpticalFlowTransitionModel,
    'style_transfer': StyleTransferTransitionModel
}


def get_model(model_type: str, **kwargs) -> AITransitionModelBase:
    """
    Get an AI model instance by type

    Args:
        model_type: Type of model ('diffusion', 'optical_flow', 'style_transfer')
        **kwargs: Additional model parameters

    Returns:
        Model instance
    """
    if model_type not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model type: {model_type}")

    model_class = MODEL_REGISTRY[model_type]
    return model_class(**kwargs)


# Export classes and functions
__all__ = [
    'AITransitionModelBase',
    'DiffusionTransitionModel',
    'OpticalFlowTransitionModel',
    'StyleTransferTransitionModel',
    'get_model',
    'MODEL_REGISTRY'
]