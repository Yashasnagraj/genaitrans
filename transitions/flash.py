"""
Flash Transition Effect
White flash fade in/out between clips
Simulates camera flash or bright light transition
"""

import numpy as np
from .utils import (
    ease_in_out_cubic, clamp01, alpha_blend,
    apply_vignette
)


def flash(frame_a, frame_b, progress,
          peak_position=0.5,
          flash_color=(255, 255, 255),
          intensity=1.0,
          fade_curve='triangular'):
    """
    Create a flash transition between two frames
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        peak_position: Where the flash peaks (0.5 = middle)
        flash_color: Color of the flash (BGR tuple)
        intensity: Maximum flash intensity (0.0 to 1.0)
        fade_curve: Type of fade ('triangular', 'smooth', 'sharp')
    
    Returns:
        Blended frame with flash effect
    """
    p = clamp01(progress)
    
    # Calculate flash intensity based on progress and curve type
    if fade_curve == 'triangular':
        # Simple triangular curve
        if p <= peak_position:
            flash_alpha = (p / peak_position) * intensity
        else:
            flash_alpha = (1.0 - (p - peak_position) / (1.0 - peak_position)) * intensity
    
    elif fade_curve == 'smooth':
        # Smooth sine-based curve
        flash_alpha = np.sin(p * np.pi) * intensity
    
    elif fade_curve == 'sharp':
        # Sharp peak with faster fade
        if p <= peak_position:
            flash_alpha = np.power(p / peak_position, 0.5) * intensity
        else:
            flash_alpha = np.power(1.0 - (p - peak_position) / (1.0 - peak_position), 2) * intensity
    
    else:
        flash_alpha = 0.0
    
    flash_alpha = clamp01(flash_alpha)
    
    # Create flash overlay
    h, w = frame_a.shape[:2]
    flash_overlay = np.full((h, w, 3), flash_color, dtype=np.uint8)
    
    # Blend between frames with easing
    blend_progress = ease_in_out_cubic(p)
    base_blend = alpha_blend(frame_a, frame_b, blend_progress)
    
    # Apply flash overlay
    if flash_alpha > 0:
        result = alpha_blend(base_blend, flash_overlay, flash_alpha)
    else:
        result = base_blend
    
    return result


def flash_with_exposure(frame_a, frame_b, progress,
                        exposure_boost=2.0,
                        bloom_radius=15):
    """
    Flash transition with exposure adjustment and bloom effect
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        exposure_boost: How much to boost exposure at peak
        bloom_radius: Radius for bloom/glow effect
    
    Returns:
        Frame with advanced flash effect
    """
    import cv2
    
    # Get basic flash
    result = flash(frame_a, frame_b, progress)
    
    # Calculate effect intensity
    effect_intensity = np.sin(progress * np.pi)
    
    if effect_intensity > 0.1:
        # Exposure adjustment
        exposure_factor = 1.0 + (exposure_boost - 1.0) * effect_intensity
        result_float = result.astype(np.float32)
        result_float *= exposure_factor
        
        # Add bloom effect for bright areas
        if bloom_radius > 0:
            # Extract bright areas
            gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
            _, bright_mask = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
            
            # Create bloom
            bloom = cv2.GaussianBlur(result, (0, 0), bloom_radius)
            bloom_mask = cv2.GaussianBlur(bright_mask, (0, 0), bloom_radius / 2)
            bloom_mask = bloom_mask.astype(np.float32) / 255.0
            bloom_mask = np.stack([bloom_mask] * 3, axis=-1)
            
            # Apply bloom
            result_float = result_float * (1 - bloom_mask * 0.5) + bloom.astype(np.float32) * bloom_mask * 0.5
        
        result = result_float.clip(0, 255).astype(np.uint8)
    
    return result


def strobe_flash(frame_a, frame_b, progress,
                 strobe_count=3,
                 strobe_duration=0.3):
    """
    Multiple flash strobe effect
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        strobe_count: Number of flashes
        strobe_duration: Duration of strobe section (0-1)
    
    Returns:
        Frame with strobe flash effect
    """
    p = clamp01(progress)
    
    # Determine if we're in strobe section
    strobe_start = 0.5 - strobe_duration / 2
    strobe_end = 0.5 + strobe_duration / 2
    
    if strobe_start <= p <= strobe_end:
        # Calculate strobe position within section
        strobe_progress = (p - strobe_start) / strobe_duration
        strobe_phase = (strobe_progress * strobe_count * 2) % 1.0
        
        # Create on/off pattern
        if strobe_phase < 0.5:
            flash_intensity = 0.8
        else:
            flash_intensity = 0.0
    else:
        flash_intensity = 0.0
    
    # Blend frames
    blend_progress = ease_in_out_cubic(p)
    base_blend = alpha_blend(frame_a, frame_b, blend_progress)
    
    # Apply flash
    if flash_intensity > 0:
        white = np.full_like(base_blend, 255)
        result = alpha_blend(base_blend, white, flash_intensity)
    else:
        result = base_blend
    
    return result


def colored_flash(frame_a, frame_b, progress,
                  start_color=(255, 200, 100),  # Warm white
                  end_color=(100, 200, 255),    # Cool white
                  use_vignette=True):
    """
    Flash transition with color temperature change
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        start_color: Flash color at start (BGR)
        end_color: Flash color at end (BGR)
        use_vignette: Apply vignette to flash
    
    Returns:
        Frame with colored flash effect
    """
    p = clamp01(progress)
    
    # Calculate flash intensity
    flash_intensity = np.sin(p * np.pi)
    
    if flash_intensity > 0:
        # Interpolate flash color
        color_blend = ease_in_out_cubic(p)
        flash_color = tuple(
            int(start_color[i] * (1 - color_blend) + end_color[i] * color_blend)
            for i in range(3)
        )
        
        # Create colored flash overlay
        h, w = frame_a.shape[:2]
        flash_overlay = np.full((h, w, 3), flash_color, dtype=np.uint8)
        
        # Apply vignette to flash if requested
        if use_vignette:
            flash_overlay = apply_vignette(flash_overlay, strength=1.5)
        
        # Blend frames
        blend_progress = ease_in_out_cubic(p)
        base_blend = alpha_blend(frame_a, frame_b, blend_progress)
        
        # Apply flash
        result = alpha_blend(base_blend, flash_overlay, flash_intensity * 0.8)
    else:
        # Just blend frames
        blend_progress = ease_in_out_cubic(p)
        result = alpha_blend(frame_a, frame_b, blend_progress)
    
    return result


def create_flash_sequence(frames_a, frames_b, duration_frames,
                         flash_type='standard',
                         **kwargs):
    """
    Create a sequence of frames for a flash transition
    
    Args:
        frames_a: List of frames from first clip
        frames_b: List of frames from second clip
        duration_frames: Number of frames for transition
        flash_type: Type of flash ('standard', 'exposure', 'strobe', 'colored')
        **kwargs: Additional arguments for flash function
    
    Returns:
        List of transition frames
    """
    transition_frames = []
    
    # Select flash function
    flash_functions = {
        'standard': flash,
        'exposure': flash_with_exposure,
        'strobe': strobe_flash,
        'colored': colored_flash
    }
    
    flash_func = flash_functions.get(flash_type, flash)
    
    # Ensure we have enough frames
    half_duration = duration_frames // 2
    if len(frames_a) < half_duration:
        frames_a = frames_a + [frames_a[-1]] * (half_duration - len(frames_a))
    if len(frames_b) < half_duration:
        frames_b = [frames_b[0]] * (half_duration - len(frames_b)) + frames_b
    
    for i in range(duration_frames):
        progress = i / (duration_frames - 1)
        
        # Select appropriate frames
        if i < half_duration:
            frame_a = frames_a[-(half_duration - i)]
            frame_b = frames_b[0]
        else:
            frame_a = frames_a[-1]
            frame_b = frames_b[i - half_duration]
        
        # Apply transition
        result = flash_func(frame_a, frame_b, progress, **kwargs)
        transition_frames.append(result)
    
    return transition_frames