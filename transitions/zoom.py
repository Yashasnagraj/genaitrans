"""
Zoom Transition Effect
Accelerating zoom in/out with radial blur
Creates dynamic depth-based transitions
"""

import numpy as np
import cv2
from .utils import (
    ease_in_out_quint, ease_in_cubic, ease_out_cubic,
    clamp01, alpha_blend, zoom as zoom_image,
    multi_sample_blend
)


def zoom_transition(frame_a, frame_b, progress,
                   mode='in',
                   max_scale=3.0,
                   blur_samples=12,
                   blur_intensity=1.0,
                   easing_power=3.0):
    """
    Create a zoom transition between two frames
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        mode: 'in' (zoom into B) or 'out' (zoom out from A)
        max_scale: Maximum zoom factor
        blur_samples: Number of samples for motion blur
        blur_intensity: Intensity of radial blur
        easing_power: Power for easing function (higher = more dramatic)
    
    Returns:
        Blended frame with zoom effect
    """
    p = clamp01(progress)
    
    # Calculate eased progress for smooth acceleration
    if mode == 'in':
        # Accelerate into zoom
        eased_p = np.power(p, easing_power)
    else:
        # Decelerate out of zoom
        eased_p = 1.0 - np.power(1.0 - p, easing_power)
    
    # Calculate velocity (derivative) for blur intensity
    velocity = abs(np.power(p + 0.01, easing_power) - 
                  np.power(p - 0.01, easing_power)) * 50
    
    # Collect samples for motion blur
    frames = []
    for i in range(blur_samples):
        t = i / (blur_samples - 1) if blur_samples > 1 else 0
        
        # Add variation to create radial blur effect
        sample_variation = 0.1 * t * blur_intensity * velocity
        
        if mode == 'in':
            # Zoom into frame B
            scale_a = 1.0 + (max_scale - 1.0) * (eased_p + sample_variation)
            scale_b = max_scale - (max_scale - 1.0) * (eased_p - sample_variation)
            
            # Ensure scales stay within bounds
            scale_a = min(max_scale, max(1.0, scale_a))
            scale_b = max(1.0, min(max_scale, scale_b))
            
        else:  # mode == 'out'
            # Zoom out from frame A
            scale_a = max_scale - (max_scale - 1.0) * (eased_p - sample_variation)
            scale_b = 1.0 + (max_scale - 1.0) * (eased_p + sample_variation)
            
            # Ensure scales stay within bounds
            scale_a = max(1.0, min(max_scale, scale_a))
            scale_b = min(max_scale, max(1.0, scale_b))
        
        # Apply zoom to frames
        zoomed_a = zoom_image(frame_a, scale_a)
        zoomed_b = zoom_image(frame_b, scale_b)
        
        # Blend based on progress
        blended = alpha_blend(zoomed_a, zoomed_b, p)
        frames.append(blended)
    
    # Average all samples for motion blur effect
    return multi_sample_blend(frames)


def zoom_rotate_transition(frame_a, frame_b, progress,
                          rotation_amount=30,
                          zoom_mode='in',
                          max_scale=2.5):
    """
    Zoom transition with rotation for extra dynamism
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        rotation_amount: Max rotation in degrees
        zoom_mode: 'in' or 'out'
        max_scale: Maximum zoom factor
    
    Returns:
        Frame with zoom and rotation
    """
    from .utils import rotate
    
    p = clamp01(progress)
    
    # Get base zoom transition
    result = zoom_transition(frame_a, frame_b, p, zoom_mode, max_scale)
    
    # Add rotation based on progress
    rotation_progress = np.sin(p * np.pi)  # Peak rotation at middle
    angle = rotation_amount * rotation_progress
    
    if angle != 0:
        result = rotate(result, angle)
    
    return result


def dolly_zoom_transition(frame_a, frame_b, progress,
                         zoom_center=None,
                         perspective_strength=0.3):
    """
    Dolly zoom (vertigo) effect transition
    Zooms while maintaining subject size through counter-movement
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        zoom_center: Center point for zoom (None = frame center)
        perspective_strength: Strength of perspective distortion
    
    Returns:
        Frame with dolly zoom effect
    """
    p = ease_in_out_quint(clamp01(progress))
    h, w = frame_a.shape[:2]
    
    # Set zoom center
    if zoom_center is None:
        cx, cy = w // 2, h // 2
    else:
        cx, cy = zoom_center
    
    # Calculate zoom and counter-movement
    zoom_factor = 1.0 + p * 1.5
    
    # Apply perspective-like distortion
    if perspective_strength > 0:
        # Create perspective transformation matrix
        src_points = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        
        # Distort corners based on progress
        offset = int(w * perspective_strength * p)
        dst_points = np.float32([
            [offset, offset],
            [w - offset, offset],
            [w - offset * 2, h - offset * 2],
            [offset * 2, h - offset * 2]
        ])
        
        # Apply perspective transform
        M = cv2.getPerspectiveTransform(src_points, dst_points)
        frame_a_warped = cv2.warpPerspective(frame_a, M, (w, h))
        
        M = cv2.getPerspectiveTransform(dst_points, src_points)
        frame_b_warped = cv2.warpPerspective(frame_b, M, (w, h))
    else:
        frame_a_warped = frame_a
        frame_b_warped = frame_b
    
    # Apply zoom
    zoomed_a = zoom_image(frame_a_warped, 1.0 + (zoom_factor - 1.0) * (1 - p))
    zoomed_b = zoom_image(frame_b_warped, zoom_factor - (zoom_factor - 1.0) * p)
    
    # Blend
    return alpha_blend(zoomed_a, zoomed_b, p)


def crash_zoom_transition(frame_a, frame_b, progress,
                         shake_intensity=10,
                         chromatic_aberration=True):
    """
    Dramatic crash zoom with shake and effects
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        shake_intensity: Camera shake intensity
        chromatic_aberration: Add color channel separation
    
    Returns:
        Frame with crash zoom effect
    """
    from .utils import translate
    
    p = clamp01(progress)
    
    # Very aggressive easing for "crash" effect
    eased_p = np.power(p, 5)
    
    # Calculate zoom with overshoot
    if p < 0.8:
        zoom_factor = 1.0 + eased_p * 3.0
    else:
        # Pull back slightly at the end
        overshoot = (p - 0.8) / 0.2
        zoom_factor = 4.0 - overshoot * 0.5
    
    # Add shake based on velocity
    velocity = abs(np.power(p + 0.01, 5) - np.power(p - 0.01, 5)) * 100
    shake_x = np.random.randint(-shake_intensity, shake_intensity) * velocity / 10
    shake_y = np.random.randint(-shake_intensity, shake_intensity) * velocity / 10
    
    # Apply zoom
    zoomed_a = zoom_image(frame_a, zoom_factor)
    zoomed_b = zoom_image(frame_b, max(1.0, 4.0 - zoom_factor))
    
    # Add shake
    if shake_x != 0 or shake_y != 0:
        zoomed_a = translate(zoomed_a, shake_x, shake_y)
        zoomed_b = translate(zoomed_b, -shake_x, -shake_y)
    
    # Blend frames
    result = alpha_blend(zoomed_a, zoomed_b, p)
    
    # Add chromatic aberration if requested
    if chromatic_aberration and velocity > 0.5:
        b, g, r = cv2.split(result)
        
        # Shift color channels slightly
        shift = int(velocity * 2)
        r = translate(r, shift, 0)
        b = translate(b, -shift, 0)
        
        result = cv2.merge([b, g, r])
    
    return result


def lens_zoom_transition(frame_a, frame_b, progress,
                        barrel_distortion=0.3,
                        vignette_strength=0.5):
    """
    Lens-style zoom with optical effects
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        barrel_distortion: Amount of barrel/pincushion distortion
        vignette_strength: Vignette effect strength
    
    Returns:
        Frame with lens zoom effect
    """
    from .utils import apply_vignette
    
    p = ease_in_out_quint(clamp01(progress))
    h, w = frame_a.shape[:2]
    
    # Create distortion map for barrel effect
    if barrel_distortion > 0:
        # Create mesh grid
        x, y = np.meshgrid(np.arange(w), np.arange(h))
        
        # Center coordinates
        cx, cy = w / 2, h / 2
        
        # Normalized coordinates
        x_norm = (x - cx) / cx
        y_norm = (y - cy) / cy
        
        # Radial distance
        r = np.sqrt(x_norm**2 + y_norm**2)
        
        # Barrel distortion factor
        distortion = 1.0 + barrel_distortion * p * r**2
        
        # New coordinates
        x_dist = cx + (x - cx) * distortion
        y_dist = cy + (y - cy) * distortion
        
        # Remap frames
        map_x = x_dist.astype(np.float32)
        map_y = y_dist.astype(np.float32)
        
        frame_a_dist = cv2.remap(frame_a, map_x, map_y, cv2.INTER_LINEAR)
        frame_b_dist = cv2.remap(frame_b, map_x, map_y, cv2.INTER_LINEAR)
    else:
        frame_a_dist = frame_a
        frame_b_dist = frame_b
    
    # Apply zoom
    zoom_factor = 1.0 + p * 2.0
    zoomed_a = zoom_image(frame_a_dist, zoom_factor)
    zoomed_b = zoom_image(frame_b_dist, 3.0 - zoom_factor)
    
    # Blend
    result = alpha_blend(zoomed_a, zoomed_b, p)
    
    # Apply vignette
    if vignette_strength > 0:
        vignette_amount = vignette_strength * np.sin(p * np.pi)
        result = apply_vignette(result, vignette_amount)
    
    return result


def create_zoom_sequence(frames_a, frames_b, duration_frames,
                        zoom_type='standard',
                        mode='in',
                        **kwargs):
    """
    Create a sequence of frames for a zoom transition
    
    Args:
        frames_a: List of frames from first clip
        frames_b: List of frames from second clip
        duration_frames: Number of frames for transition
        zoom_type: 'standard', 'rotate', 'dolly', 'crash', 'lens'
        mode: 'in' or 'out' for standard zoom
        **kwargs: Additional arguments for zoom function
    
    Returns:
        List of transition frames
    """
    transition_frames = []
    
    # Select zoom function
    zoom_functions = {
        'standard': zoom_transition,
        'rotate': zoom_rotate_transition,
        'dolly': dolly_zoom_transition,
        'crash': crash_zoom_transition,
        'lens': lens_zoom_transition
    }
    
    zoom_func = zoom_functions.get(zoom_type, zoom_transition)
    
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
        if zoom_type == 'standard':
            result = zoom_func(frame_a, frame_b, progress, mode, **kwargs)
        else:
            result = zoom_func(frame_a, frame_b, progress, **kwargs)
        
        transition_frames.append(result)
    
    return transition_frames