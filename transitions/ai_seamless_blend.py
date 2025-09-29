"""
AI Seamless Blend Transitions
Leverages AI models for semantic morphing and smooth transitions
"""

import numpy as np
import cv2
from typing import List, Optional, Dict, Any
import os
from pathlib import Path

from .utils import (
    ease_in_out_cubic, clamp01, alpha_blend
)
from .ai_models import (
    get_model, AITransitionModelBase,
    DiffusionTransitionModel, OpticalFlowTransitionModel
)


# Global model cache to avoid reloading
_MODEL_CACHE: Dict[str, AITransitionModelBase] = {}


def get_or_load_model(model_type: str, **kwargs) -> AITransitionModelBase:
    """
    Get or load an AI model with caching

    Args:
        model_type: Type of model to load
        **kwargs: Model parameters

    Returns:
        Loaded model instance
    """
    global _MODEL_CACHE

    if model_type not in _MODEL_CACHE:
        print(f"Loading {model_type} model...")
        model = get_model(model_type, **kwargs)
        model.load_model()
        _MODEL_CACHE[model_type] = model

    return _MODEL_CACHE[model_type]


def ai_seamless_blend(frame_a, frame_b, progress,
                      model_type='optical_flow',
                      cache_enabled=True,
                      fallback_on_error=True,
                      **kwargs):
    """
    Create an AI-powered seamless blend transition

    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        model_type: AI model to use ('diffusion', 'optical_flow')
        cache_enabled: Use caching for generated frames
        fallback_on_error: Fall back to simple blend on error
        **kwargs: Additional model-specific parameters

    Returns:
        Blended frame using AI interpolation
    """
    p = clamp01(progress)

    try:
        # Load the AI model
        model = get_or_load_model(model_type, cache_dir="./ai_cache" if cache_enabled else None)

        # For seamless blend, we need to generate intermediate frames
        # We'll generate a small sequence and pick the right frame
        num_frames = 30  # Generate 30 frames for smooth transition

        # Generate cache key for this specific transition
        cache_key = model.get_cache_key(frame_a, frame_b, num_frames, **kwargs)

        # Check if we have cached frames
        if cache_enabled:
            cached_frames = model.load_from_cache(cache_key)
        else:
            cached_frames = None

        if cached_frames is None:
            # Generate new frames
            frames = model.generate_transition_frames(
                frame_a, frame_b, num_frames, **kwargs
            )

            # Cache if enabled
            if cache_enabled and frames:
                model.save_to_cache(cache_key, frames)
        else:
            frames = cached_frames

        # Select the appropriate frame based on progress
        frame_index = int(p * (num_frames - 1))
        frame_index = min(max(frame_index, 0), len(frames) - 1)

        return frames[frame_index]

    except Exception as e:
        print(f"AI seamless blend failed: {e}")

        if fallback_on_error:
            # Fall back to simple alpha blend
            return alpha_blend(frame_a, frame_b, ease_in_out_cubic(p))
        else:
            raise


def ai_morph_transition(frame_a, frame_b, progress,
                        morph_type='face',
                        detection_confidence=0.5,
                        smooth_factor=0.8,
                        **kwargs):
    """
    AI-powered morphing transition for faces or objects

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        morph_type: Type of morphing ('face', 'object', 'semantic')
        detection_confidence: Minimum confidence for detection
        smooth_factor: Smoothing factor for morph

    Returns:
        Morphed frame
    """
    p = clamp01(progress)

    try:
        # For face morphing, we need face detection and landmark extraction
        if morph_type == 'face':
            return _face_morph(frame_a, frame_b, p, detection_confidence, smooth_factor)
        elif morph_type == 'object':
            return _object_morph(frame_a, frame_b, p, detection_confidence)
        else:  # semantic
            return _semantic_morph(frame_a, frame_b, p, **kwargs)

    except Exception as e:
        print(f"AI morph failed: {e}")
        # Fallback to diffusion-based blend
        return ai_seamless_blend(frame_a, frame_b, p, model_type='diffusion', **kwargs)


def _face_morph(frame_a, frame_b, progress, confidence, smooth):
    """
    Morph between faces using facial landmarks

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Morph progress
        confidence: Detection confidence
        smooth: Smoothing factor

    Returns:
        Morphed frame
    """
    # Try to use dlib or mediapipe for face detection
    try:
        import dlib
        import mediapipe as mp

        # Initialize face detection
        mp_face_mesh = mp.solutions.face_mesh
        face_mesh = mp_face_mesh.FaceMesh(
            static_image_mode=True,
            max_num_faces=1,
            min_detection_confidence=confidence
        )

        # Convert BGR to RGB for mediapipe
        rgb_a = cv2.cvtColor(frame_a, cv2.COLOR_BGR2RGB)
        rgb_b = cv2.cvtColor(frame_b, cv2.COLOR_BGR2RGB)

        # Detect faces and landmarks
        results_a = face_mesh.process(rgb_a)
        results_b = face_mesh.process(rgb_b)

        if results_a.multi_face_landmarks and results_b.multi_face_landmarks:
            # Get landmarks
            landmarks_a = results_a.multi_face_landmarks[0]
            landmarks_b = results_b.multi_face_landmarks[0]

            # Convert to numpy arrays
            h, w = frame_a.shape[:2]
            points_a = np.array([(lm.x * w, lm.y * h) for lm in landmarks_a.landmark])
            points_b = np.array([(lm.x * w, lm.y * h) for lm in landmarks_b.landmark])

            # Interpolate landmarks
            points_morphed = (1 - progress) * points_a + progress * points_b

            # Create Delaunay triangulation
            rect = (0, 0, w, h)
            subdiv = cv2.Subdiv2D(rect)
            for p in points_morphed:
                subdiv.insert((float(p[0]), float(p[1])))

            triangles = subdiv.getTriangleList()

            # Warp triangles and blend
            morphed = np.zeros_like(frame_a, dtype=np.float32)

            for t in triangles:
                if _is_valid_triangle(t, w, h):
                    # Find corresponding triangles in source images
                    # and warp them to morphed position
                    _warp_triangle(frame_a, frame_b, morphed, t, progress)

            # Apply smoothing
            if smooth > 0:
                morphed = cv2.bilateralFilter(
                    morphed.astype(np.uint8),
                    int(15 * smooth),
                    80 * smooth,
                    80 * smooth
                )

            return morphed.astype(np.uint8)

    except ImportError:
        print("Face morphing libraries not available")

    # Fallback to optical flow morph
    return ai_seamless_blend(frame_a, frame_b, progress, model_type='optical_flow')


def _is_valid_triangle(triangle, width, height):
    """Check if triangle is within image bounds"""
    for i in range(0, 6, 2):
        if triangle[i] < 0 or triangle[i] > width:
            return False
        if triangle[i+1] < 0 or triangle[i+1] > height:
            return False
    return True


def _warp_triangle(img1, img2, img_out, triangle, progress):
    """Warp triangle from source images to output"""
    # This is a simplified version - full implementation would
    # calculate affine transforms and warp triangles properly
    pass


def _object_morph(frame_a, frame_b, progress, confidence):
    """
    Morph between detected objects

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Morph progress
        confidence: Detection confidence

    Returns:
        Morphed frame
    """
    # Use segmentation to identify objects
    try:
        # Try to use SAM (Segment Anything) or similar
        import torch
        from segment_anything import SamPredictor, sam_model_registry

        # This would require SAM model setup
        # For now, fallback to optical flow
        return ai_seamless_blend(frame_a, frame_b, progress, model_type='optical_flow')

    except ImportError:
        # Fallback to edge-based morphing
        edges_a = cv2.Canny(frame_a, 50, 150)
        edges_b = cv2.Canny(frame_b, 50, 150)

        # Simple edge blend
        edges_blend = cv2.addWeighted(edges_a, 1-progress, edges_b, progress, 0)

        # Use edges as mask for blending
        mask = edges_blend.astype(np.float32) / 255.0
        result = frame_a * (1 - mask[..., np.newaxis]) + frame_b * mask[..., np.newaxis]

        return result.astype(np.uint8)


def _semantic_morph(frame_a, frame_b, progress, **kwargs):
    """
    Semantic morphing using diffusion models

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Morph progress

    Returns:
        Morphed frame
    """
    # Use diffusion model for semantic understanding
    return ai_seamless_blend(frame_a, frame_b, progress, model_type='diffusion', **kwargs)


def ai_style_transfer(frame_a, frame_b, progress,
                      style='artistic',
                      style_strength=1.0,
                      preserve_content=0.7,
                      **kwargs):
    """
    AI-powered style transfer transition

    Args:
        frame_a: First frame (content)
        frame_b: Second frame (style reference or target)
        progress: Transition progress
        style: Style preset ('artistic', 'sketch', 'watercolor', 'oil')
        style_strength: Strength of style application
        preserve_content: How much to preserve original content

    Returns:
        Frame with progressive style transfer
    """
    p = clamp01(progress)

    try:
        # Load style transfer model
        model = get_or_load_model('style_transfer')

        # Apply progressive style transfer
        styled_frames = model.generate_transition_frames(
            frame_a, frame_b,
            duration_frames=1,  # Single frame at current progress
            style_strength=style_strength * p,
            preserve_content=preserve_content,
            style_type=style,
            **kwargs
        )

        if styled_frames:
            return styled_frames[0]

    except Exception as e:
        print(f"Style transfer failed: {e}")

    # Fallback to simple blend with color adjustment
    # Simulate style transfer with color manipulation
    result = alpha_blend(frame_a, frame_b, p)

    if style == 'sketch':
        # Convert to sketch-like appearance
        gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
        edges = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                      cv2.THRESH_BINARY, 9, 10)
        edges_colored = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        result = alpha_blend(result, edges_colored, p * style_strength)

    elif style == 'watercolor':
        # Simulate watercolor with bilateral filter
        result = cv2.bilateralFilter(result, 15, 80, 80)
        result = cv2.stylization(result, sigma_s=60, sigma_r=0.6)

    elif style == 'oil':
        # Simulate oil painting
        result = cv2.xphoto.oilPainting(result, 7, 1)

    return result


# Pre-computed transition sequences for better performance
class AITransitionSequence:
    """
    Pre-compute and cache entire AI transition sequences
    """

    def __init__(self, frame_a, frame_b, transition_type, duration_frames, **kwargs):
        """
        Initialize and pre-compute transition sequence

        Args:
            frame_a: Start frame
            frame_b: End frame
            transition_type: Type of AI transition
            duration_frames: Number of frames in sequence
            **kwargs: Transition parameters
        """
        self.frame_a = frame_a
        self.frame_b = frame_b
        self.transition_type = transition_type
        self.duration_frames = duration_frames
        self.kwargs = kwargs
        self.frames = None
        self._precompute()

    def _precompute(self):
        """Pre-compute all frames in the sequence"""
        print(f"Pre-computing {self.transition_type} transition ({self.duration_frames} frames)...")

        self.frames = []
        for i in range(self.duration_frames):
            progress = i / (self.duration_frames - 1) if self.duration_frames > 1 else 0

            if self.transition_type == 'seamless_blend':
                frame = ai_seamless_blend(self.frame_a, self.frame_b, progress, **self.kwargs)
            elif self.transition_type == 'morph':
                frame = ai_morph_transition(self.frame_a, self.frame_b, progress, **self.kwargs)
            elif self.transition_type == 'style_transfer':
                frame = ai_style_transfer(self.frame_a, self.frame_b, progress, **self.kwargs)
            else:
                # Default to seamless blend
                frame = ai_seamless_blend(self.frame_a, self.frame_b, progress, **self.kwargs)

            self.frames.append(frame)

        print(f"Pre-computation complete. {len(self.frames)} frames ready.")

    def get_frame(self, index):
        """
        Get a specific frame from the sequence

        Args:
            index: Frame index

        Returns:
            Frame at index
        """
        if self.frames and 0 <= index < len(self.frames):
            return self.frames[index]
        return None

    def get_frame_at_progress(self, progress):
        """
        Get frame at specific progress point

        Args:
            progress: Progress value (0-1)

        Returns:
            Interpolated frame
        """
        if not self.frames:
            return None

        index = int(progress * (len(self.frames) - 1))
        return self.get_frame(index)


# Export functions
__all__ = [
    'ai_seamless_blend',
    'ai_morph_transition',
    'ai_style_transfer',
    'AITransitionSequence',
    'get_or_load_model'
]