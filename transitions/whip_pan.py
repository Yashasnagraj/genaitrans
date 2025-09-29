"""
Whip Pan Transition Effect
Fast horizontal/vertical panning with motion blur
Simulates quick camera movement between scenes
"""

import numpy as np
from .utils import (
    ease_in_out_quint, clamp01, alpha_blend, 
    translate, multi_sample_blend, directional_kernel
)
import cv2


def whip_pan(frame_a, frame_b, progress, 
             direction='left_to_right', 
             strength=1.5, 
             blur_samples=12,
             blur_intensity=150.0):
    """
    Create a whip pan transition between two frames
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        direction: Pan direction ('left_to_right', 'right_to_left', 
                  'top_to_bottom', 'bottom_to_top')
        strength: How far to pan (multiplier of frame dimension)
        blur_samples: Number of samples for motion blur
        blur_intensity: Maximum blur length in pixels
    
    Returns:
        Blended frame with whip pan effect
    """
    # Apply easing for natural acceleration/deceleration
    p = ease_in_out_quint(clamp01(progress))
    h, w = frame_a.shape[:2]
    
    # Calculate base displacement
    if direction in ('left_to_right', 'lr'):
        dx_base = int(w * strength)
        dy_base = 0
        blur_angle = 0
    elif direction in ('right_to_left', 'rl'):
        dx_base = -int(w * strength)
        dy_base = 0
        blur_angle = 180
    elif direction in ('top_to_bottom', 'tb'):
        dx_base = 0
        dy_base = int(h * strength)
        blur_angle = 90
    elif direction in ('bottom_to_top', 'bt'):
        dx_base = 0
        dy_base = -int(h * strength)
        blur_angle = 270
    else:
        dx_base = int(w * strength)
        dy_base = 0
        blur_angle = 0
    
    # First half: accelerate out from frame A
    # Second half: decelerate into frame B
    is_first_half = progress < 0.5
    
    if is_first_half:
        # Accelerating phase - frame A moves out
        local_progress = progress * 2  # 0 to 1 for first half
        eased_local = ease_in_out_quint(local_progress)
        
        # Calculate velocity for blur (derivative of easing)
        velocity = abs(eased_local - ease_in_out_quint(max(0, local_progress - 0.01))) * 100
        
        # Apply motion blur based on velocity
        blur_length = min(blur_intensity, velocity * blur_intensity / 2)
        if blur_length > 1:
            kernel = directional_kernel(blur_length, blur_angle)
            frame_a = cv2.filter2D(frame_a, -1, kernel)
        
        # Create samples for motion blur effect
        frames = []
        for i in range(blur_samples):
            t = i / (blur_samples - 1)
            sample_progress = eased_local * (0.8 + 0.2 * t)  # Slight spread
            
            # Calculate displacement for this sample
            dx = int(dx_base * sample_progress * p)
            dy = int(dy_base * sample_progress * p)
            
            # Translate frame A
            a_shifted = translate(frame_a, -dx, -dy)
            frames.append(a_shifted)
        
        return multi_sample_blend(frames)
    
    else:
        # Decelerating phase - frame B moves in
        local_progress = (progress - 0.5) * 2  # 0 to 1 for second half
        eased_local = ease_in_out_quint(local_progress)
        
        # Calculate velocity for blur
        velocity = abs(ease_in_out_quint(min(1, local_progress + 0.01)) - eased_local) * 100
        
        # Apply motion blur
        blur_length = min(blur_intensity, velocity * blur_intensity / 2)
        if blur_length > 1:
            kernel = directional_kernel(blur_length, blur_angle)
            frame_b = cv2.filter2D(frame_b, -1, kernel)
        
        # Create samples for motion blur
        frames = []
        for i in range(blur_samples):
            t = i / (blur_samples - 1)
            sample_progress = (1 - eased_local) * (0.8 + 0.2 * (1 - t))
            
            # Calculate displacement for this sample
            dx = int(dx_base * sample_progress)
            dy = int(dy_base * sample_progress)
            
            # Translate frame B
            b_shifted = translate(frame_b, dx, dy)
            frames.append(b_shifted)
        
        return multi_sample_blend(frames)


def whip_pan_advanced(frame_a, frame_b, progress,
                      direction='left_to_right',
                      rotation_amount=15,
                      zoom_amount=0.2):
    """
    Advanced whip pan with rotation and zoom
    
    Adds slight rotation and zoom for more dynamic effect
    """
    from .utils import rotate, zoom
    
    # Get base whip pan
    base_result = whip_pan(frame_a, frame_b, progress, direction)
    
    # Apply slight rotation during peak velocity
    velocity = abs(0.5 - progress) * 2  # Peak at midpoint
    if velocity > 0.3:
        angle = rotation_amount * (1 - velocity) * np.sign(0.5 - progress)
        base_result = rotate(base_result, angle)
    
    # Apply slight zoom during transition
    zoom_factor = 1.0 + zoom_amount * np.sin(progress * np.pi)
    if zoom_factor != 1.0:
        base_result = zoom(base_result, zoom_factor)
    
    return base_result


def create_whip_pan_sequence(frames_a, frames_b, duration_frames,
                            direction='left_to_right',
                            **kwargs):
    """
    Create a sequence of frames for a whip pan transition
    
    Args:
        frames_a: List of frames from first clip
        frames_b: List of frames from second clip
        duration_frames: Number of frames for transition
        direction: Pan direction
        **kwargs: Additional arguments for whip_pan function
    
    Returns:
        List of transition frames
    """
    transition_frames = []
    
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
        result = whip_pan(frame_a, frame_b, progress, direction, **kwargs)
        transition_frames.append(result)
    
    return transition_frames