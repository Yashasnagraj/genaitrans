"""
Blur Transition Effect
Directional and radial motion blur transitions
Creates smooth, cinematic transitions with various blur styles
"""

import numpy as np
import cv2
from .utils import (
    ease_in_out_cubic, clamp01, alpha_blend,
    directional_kernel, multi_sample_blend
)


def directional_blur_transition(frame_a, frame_b, progress,
                               angle=0,
                               max_blur_length=100,
                               blur_curve='sine'):
    """
    Create a directional blur transition between two frames
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        angle: Blur direction in degrees (0 = horizontal, 90 = vertical)
        max_blur_length: Maximum blur length in pixels
        blur_curve: Type of blur intensity curve ('sine', 'linear', 'exponential')
    
    Returns:
        Blended frame with directional blur effect
    """
    p = clamp01(progress)
    
    # Calculate blur intensity based on curve type
    if blur_curve == 'sine':
        blur_intensity = np.sin(p * np.pi)
    elif blur_curve == 'linear':
        blur_intensity = 1.0 - abs(2 * p - 1.0)
    elif blur_curve == 'exponential':
        if p < 0.5:
            blur_intensity = np.power(2 * p, 2)
        else:
            blur_intensity = np.power(2 * (1 - p), 2)
    else:
        blur_intensity = np.sin(p * np.pi)
    
    # Calculate current blur length
    blur_length = max_blur_length * blur_intensity
    
    # Apply directional blur if significant
    if blur_length > 1:
        kernel = directional_kernel(blur_length, angle)
        blurred_a = cv2.filter2D(frame_a, -1, kernel)
        blurred_b = cv2.filter2D(frame_b, -1, kernel)
    else:
        blurred_a = frame_a
        blurred_b = frame_b
    
    # Blend frames with easing
    blend_progress = ease_in_out_cubic(p)
    result = alpha_blend(blurred_a, blurred_b, blend_progress)
    
    return result


def radial_blur_transition(frame_a, frame_b, progress,
                          center=None,
                          max_blur_radius=50,
                          samples=15):
    """
    Create a radial blur transition (zoom blur from center)
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        center: Blur center point (None = frame center)
        max_blur_radius: Maximum blur radius
        samples: Number of samples for blur quality
    
    Returns:
        Frame with radial blur effect
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]
    
    # Set center point
    if center is None:
        cx, cy = w // 2, h // 2
    else:
        cx, cy = center
    
    # Calculate blur intensity
    blur_intensity = np.sin(p * np.pi)
    
    if blur_intensity > 0.01:
        # Collect samples for radial blur
        frames_a = []
        frames_b = []
        
        for i in range(samples):
            t = i / (samples - 1) if samples > 1 else 0
            
            # Calculate zoom factor for this sample
            zoom_factor = 1.0 + (blur_intensity * max_blur_radius / 100) * t
            
            # Create transformation matrix for zoom from center
            M = cv2.getRotationMatrix2D((cx, cy), 0, zoom_factor)
            
            # Apply transformation
            sample_a = cv2.warpAffine(frame_a, M, (w, h))
            sample_b = cv2.warpAffine(frame_b, M, (w, h))
            
            frames_a.append(sample_a)
            frames_b.append(sample_b)
        
        # Blend samples
        blurred_a = multi_sample_blend(frames_a)
        blurred_b = multi_sample_blend(frames_b)
    else:
        blurred_a = frame_a
        blurred_b = frame_b
    
    # Blend frames
    blend_progress = ease_in_out_cubic(p)
    result = alpha_blend(blurred_a, blurred_b, blend_progress)
    
    return result


def box_blur_transition(frame_a, frame_b, progress,
                       max_kernel_size=31):
    """
    Simple box blur transition
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        max_kernel_size: Maximum blur kernel size (must be odd)
    
    Returns:
        Frame with box blur effect
    """
    p = clamp01(progress)
    
    # Calculate blur intensity
    blur_intensity = np.sin(p * np.pi)
    
    # Calculate kernel size
    kernel_size = int(1 + blur_intensity * (max_kernel_size - 1))
    if kernel_size % 2 == 0:
        kernel_size += 1
    
    # Apply box blur
    if kernel_size > 1:
        blurred_a = cv2.boxFilter(frame_a, -1, (kernel_size, kernel_size))
        blurred_b = cv2.boxFilter(frame_b, -1, (kernel_size, kernel_size))
    else:
        blurred_a = frame_a
        blurred_b = frame_b
    
    # Blend frames
    blend_progress = ease_in_out_cubic(p)
    result = alpha_blend(blurred_a, blurred_b, blend_progress)
    
    return result


def gaussian_blur_transition(frame_a, frame_b, progress,
                            max_sigma=20):
    """
    Gaussian blur transition for smooth, natural blur
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        max_sigma: Maximum Gaussian sigma value
    
    Returns:
        Frame with Gaussian blur effect
    """
    p = clamp01(progress)
    
    # Calculate blur intensity
    blur_intensity = np.sin(p * np.pi)
    
    # Calculate sigma
    sigma = max_sigma * blur_intensity
    
    # Apply Gaussian blur
    if sigma > 0.5:
        blurred_a = cv2.GaussianBlur(frame_a, (0, 0), sigma)
        blurred_b = cv2.GaussianBlur(frame_b, (0, 0), sigma)
    else:
        blurred_a = frame_a
        blurred_b = frame_b
    
    # Blend frames
    blend_progress = ease_in_out_cubic(p)
    result = alpha_blend(blurred_a, blurred_b, blend_progress)
    
    return result


def tilt_shift_blur_transition(frame_a, frame_b, progress,
                              focus_height=0.3,
                              max_blur=15):
    """
    Tilt-shift style blur transition
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        focus_height: Height of focus band (0-1)
        max_blur: Maximum blur amount
    
    Returns:
        Frame with tilt-shift blur effect
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]
    
    # Calculate blur intensity
    blur_intensity = np.sin(p * np.pi)
    
    # Create gradient mask for tilt-shift effect
    focus_center = h // 2
    focus_band = int(h * focus_height)
    
    # Create mask
    mask = np.zeros((h, w), dtype=np.float32)
    for y in range(h):
        distance = abs(y - focus_center)
        if distance < focus_band // 2:
            mask[y, :] = 0  # In focus
        else:
            # Gradual blur increase
            blur_amount = min(1.0, (distance - focus_band // 2) / (h // 4))
            mask[y, :] = blur_amount
    
    # Apply varying blur based on mask
    if blur_intensity > 0:
        # Create multiple blur levels
        blur_levels = 5
        result_a = frame_a.copy()
        result_b = frame_b.copy()
        
        for level in range(1, blur_levels + 1):
            blur_sigma = (level / blur_levels) * max_blur * blur_intensity
            if blur_sigma > 0.5:
                blurred_a = cv2.GaussianBlur(frame_a, (0, 0), blur_sigma)
                blurred_b = cv2.GaussianBlur(frame_b, (0, 0), blur_sigma)
                
                # Apply based on mask threshold
                threshold_low = (level - 1) / blur_levels
                threshold_high = level / blur_levels
                mask_region = ((mask >= threshold_low) & (mask < threshold_high)).astype(np.float32)
                mask_3ch = np.stack([mask_region] * 3, axis=-1)
                
                result_a = result_a * (1 - mask_3ch) + blurred_a * mask_3ch
                result_b = result_b * (1 - mask_3ch) + blurred_b * mask_3ch
        
        result_a = result_a.astype(np.uint8)
        result_b = result_b.astype(np.uint8)
    else:
        result_a = frame_a
        result_b = frame_b
    
    # Blend frames
    blend_progress = ease_in_out_cubic(p)
    result = alpha_blend(result_a, result_b, blend_progress)
    
    return result


def lens_blur_transition(frame_a, frame_b, progress,
                        aperture_size=7,
                        focal_length=50):
    """
    Lens/bokeh blur transition simulating camera defocus
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        aperture_size: Size of aperture (affects blur shape)
        focal_length: Simulated focal length
    
    Returns:
        Frame with lens blur effect
    """
    p = clamp01(progress)
    
    # Calculate blur intensity
    blur_intensity = np.sin(p * np.pi)
    
    if blur_intensity > 0.01:
        # Create hexagonal kernel for lens blur
        kernel_size = int(3 + aperture_size * blur_intensity)
        if kernel_size % 2 == 0:
            kernel_size += 1
        
        # Create circular/hexagonal kernel
        kernel = np.zeros((kernel_size, kernel_size), dtype=np.float32)
        center = kernel_size // 2
        radius = kernel_size // 2
        
        for y in range(kernel_size):
            for x in range(kernel_size):
                dist = np.sqrt((x - center) ** 2 + (y - center) ** 2)
                if dist <= radius:
                    kernel[y, x] = 1.0
        
        # Normalize kernel
        kernel /= kernel.sum()
        
        # Apply lens blur
        blurred_a = cv2.filter2D(frame_a, -1, kernel)
        blurred_b = cv2.filter2D(frame_b, -1, kernel)
        
        # Add bokeh highlights (bright spots become more prominent)
        if blur_intensity > 0.3:
            # Extract bright areas
            gray_a = cv2.cvtColor(blurred_a, cv2.COLOR_BGR2GRAY)
            gray_b = cv2.cvtColor(blurred_b, cv2.COLOR_BGR2GRAY)
            
            _, bright_a = cv2.threshold(gray_a, 200, 255, cv2.THRESH_BINARY)
            _, bright_b = cv2.threshold(gray_b, 200, 255, cv2.THRESH_BINARY)
            
            # Enhance bright spots
            bright_a = cv2.GaussianBlur(bright_a, (0, 0), 2)
            bright_b = cv2.GaussianBlur(bright_b, (0, 0), 2)
            
            # Add back to image
            bright_a_3ch = np.stack([bright_a] * 3, axis=-1) / 255.0
            bright_b_3ch = np.stack([bright_b] * 3, axis=-1) / 255.0
            
            blurred_a = np.clip(blurred_a + bright_a_3ch * 30, 0, 255).astype(np.uint8)
            blurred_b = np.clip(blurred_b + bright_b_3ch * 30, 0, 255).astype(np.uint8)
    else:
        blurred_a = frame_a
        blurred_b = frame_b
    
    # Blend frames
    blend_progress = ease_in_out_cubic(p)
    result = alpha_blend(blurred_a, blurred_b, blend_progress)
    
    return result


def spiral_blur_transition(frame_a, frame_b, progress,
                         spiral_strength=30,
                         center=None):
    """
    Spiral/rotation blur transition
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        spiral_strength: Strength of spiral effect
        center: Center of spiral (None = frame center)
    
    Returns:
        Frame with spiral blur effect
    """
    from .utils import rotate
    
    p = clamp01(progress)
    h, w = frame_a.shape[:2]
    
    # Set center
    if center is None:
        cx, cy = w // 2, h // 2
    else:
        cx, cy = center
    
    # Calculate blur intensity
    blur_intensity = np.sin(p * np.pi)
    
    if blur_intensity > 0.01:
        # Create spiral blur by combining rotated samples
        samples_a = []
        samples_b = []
        num_samples = 8
        
        for i in range(num_samples):
            angle = (i / num_samples) * spiral_strength * blur_intensity
            
            # Rotate around center
            M = cv2.getRotationMatrix2D((cx, cy), angle, 1.0)
            rotated_a = cv2.warpAffine(frame_a, M, (w, h))
            rotated_b = cv2.warpAffine(frame_b, M, (w, h))
            
            samples_a.append(rotated_a)
            samples_b.append(rotated_b)
        
        # Blend samples
        blurred_a = multi_sample_blend(samples_a)
        blurred_b = multi_sample_blend(samples_b)
    else:
        blurred_a = frame_a
        blurred_b = frame_b
    
    # Blend frames
    blend_progress = ease_in_out_cubic(p)
    result = alpha_blend(blurred_a, blurred_b, blend_progress)
    
    return result


def create_blur_sequence(frames_a, frames_b, duration_frames,
                        blur_type='directional',
                        **kwargs):
    """
    Create a sequence of frames for a blur transition
    
    Args:
        frames_a: List of frames from first clip
        frames_b: List of frames from second clip
        duration_frames: Number of frames for transition
        blur_type: 'directional', 'radial', 'box', 'gaussian', 
                  'tilt_shift', 'lens', 'spiral'
        **kwargs: Additional arguments for blur function
    
    Returns:
        List of transition frames
    """
    transition_frames = []
    
    # Select blur function
    blur_functions = {
        'directional': directional_blur_transition,
        'radial': radial_blur_transition,
        'box': box_blur_transition,
        'gaussian': gaussian_blur_transition,
        'tilt_shift': tilt_shift_blur_transition,
        'lens': lens_blur_transition,
        'spiral': spiral_blur_transition
    }
    
    blur_func = blur_functions.get(blur_type, directional_blur_transition)
    
    # Use last frame of A and first frame of B for most blur types
    # For directional blur, we might want to use more frames
    if blur_type == 'directional':
        # Use multiple frames for smoother directional blur
        half_duration = duration_frames // 2
        if len(frames_a) < half_duration:
            frames_a = frames_a + [frames_a[-1]] * (half_duration - len(frames_a))
        if len(frames_b) < half_duration:
            frames_b = [frames_b[0]] * (half_duration - len(frames_b)) + frames_b
        
        for i in range(duration_frames):
            progress = i / (duration_frames - 1)
            
            if i < half_duration:
                frame_a = frames_a[-(half_duration - i)]
                frame_b = frames_b[0]
            else:
                frame_a = frames_a[-1]
                frame_b = frames_b[i - half_duration]
            
            result = blur_func(frame_a, frame_b, progress, **kwargs)
            transition_frames.append(result)
    else:
        # For other blur types, use single frames
        frame_a = frames_a[-1] if frames_a else None
        frame_b = frames_b[0] if frames_b else None
        
        if frame_a is None or frame_b is None:
            return []
        
        for i in range(duration_frames):
            progress = i / (duration_frames - 1)
            result = blur_func(frame_a, frame_b, progress, **kwargs)
            transition_frames.append(result)
    
    return transition_frames