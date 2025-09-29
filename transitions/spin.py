"""
Spin Transition Effect
360-degree rotation with motion blur
Creates dynamic spinning transitions between clips
"""

import numpy as np
import cv2
from .utils import (
    ease_in_out_quint, clamp01, alpha_blend,
    rotate, multi_sample_blend, zoom as zoom_image
)


def spin(frame_a, frame_b, progress,
         spin_degrees=360,
         blur_samples=12,
         blur_strength=1.0,
         radial_blur=True,
         zoom_during_spin=0.2):
    """
    Create a spin transition between two frames
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        spin_degrees: Total degrees of rotation
        blur_samples: Number of samples for motion blur
        blur_strength: Strength of motion blur effect
        radial_blur: Add radial blur during spin
        zoom_during_spin: Amount of zoom during spin (0 = none)
    
    Returns:
        Blended frame with spin effect
    """
    p = ease_in_out_quint(clamp01(progress))
    
    # Calculate current rotation angle
    current_angle = spin_degrees * p
    
    # Calculate velocity for blur effect
    # Derivative of easing function gives us velocity
    velocity = abs(ease_in_out_quint(min(1.0, p + 0.01)) - 
                  ease_in_out_quint(max(0.0, p - 0.01))) * 50
    
    # Collect samples for motion blur
    frames = []
    for i in range(blur_samples):
        t = i / (blur_samples - 1) if blur_samples > 1 else 0
        
        # Add variation for motion blur
        angle_variation = velocity * blur_strength * (t - 0.5) * 10
        sample_angle = current_angle + angle_variation
        
        # Calculate zoom for this sample
        if zoom_during_spin > 0:
            # Zoom peaks at middle of transition
            zoom_factor = 1.0 + zoom_during_spin * np.sin(p * np.pi)
            
            # Add slight variation for radial blur
            if radial_blur:
                zoom_variation = 0.02 * t * velocity / 10
                zoom_factor += zoom_variation
        else:
            zoom_factor = 1.0
        
        # Determine which frame to show based on progress
        if p < 0.5:
            # First half - rotate frame A
            rotated = rotate(frame_a, sample_angle)
            if zoom_factor != 1.0:
                rotated = zoom_image(rotated, zoom_factor)
            frames.append(rotated)
        else:
            # Second half - rotate frame B (counter-rotation for smooth entry)
            rotated = rotate(frame_b, sample_angle - spin_degrees)
            if zoom_factor != 1.0:
                rotated = zoom_image(rotated, zoom_factor)
            frames.append(rotated)
    
    # Blend all samples for motion blur
    result = multi_sample_blend(frames)
    
    # Add cross-fade at transition point
    if 0.45 < p < 0.55:
        # Smooth transition between frames at midpoint
        cross_fade = (p - 0.45) / 0.1
        result = alpha_blend(
            rotate(frame_a, current_angle),
            rotate(frame_b, current_angle - spin_degrees),
            cross_fade
        )
    
    return result


def barrel_roll_spin(frame_a, frame_b, progress,
                     spin_degrees=360,
                     perspective_amount=0.3):
    """
    Barrel roll effect with 3D-like perspective
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        spin_degrees: Degrees of rotation
        perspective_amount: Amount of perspective distortion
    
    Returns:
        Frame with barrel roll effect
    """
    p = ease_in_out_quint(clamp01(progress))
    h, w = frame_a.shape[:2]
    
    # Calculate rotation
    angle = spin_degrees * p
    
    # Apply perspective transformation for 3D effect
    if perspective_amount > 0:
        # Calculate perspective based on rotation angle
        perspective_factor = np.sin(np.radians(angle)) * perspective_amount
        
        # Create perspective transformation matrix
        src_points = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        
        # Distort based on rotation phase
        if p < 0.5:
            # Rotating away
            offset = int(w * abs(perspective_factor))
            dst_points = np.float32([
                [offset, 0],
                [w - offset, 0],
                [w, h],
                [0, h]
            ])
            M = cv2.getPerspectiveTransform(src_points, dst_points)
            warped = cv2.warpPerspective(frame_a, M, (w, h))
        else:
            # Rotating in
            offset = int(w * abs(perspective_factor))
            dst_points = np.float32([
                [0, 0],
                [w, 0],
                [w - offset, h],
                [offset, h]
            ])
            M = cv2.getPerspectiveTransform(src_points, dst_points)
            warped = cv2.warpPerspective(frame_b, M, (w, h))
    else:
        warped = frame_a if p < 0.5 else frame_b
    
    # Apply rotation
    result = rotate(warped, angle if p < 0.5 else angle - spin_degrees)
    
    # Add fade at transition point
    if 0.48 < p < 0.52:
        fade_progress = (p - 0.48) / 0.04
        result = alpha_blend(
            rotate(frame_a, angle),
            rotate(frame_b, angle - spin_degrees),
            fade_progress
        )
    
    return result


def multi_axis_spin(frame_a, frame_b, progress,
                   x_spin=180,
                   y_spin=360,
                   z_spin=0):
    """
    Multi-axis rotation (simulated 3D)
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        x_spin: X-axis rotation (vertical flip)
        y_spin: Y-axis rotation (horizontal flip)
        z_spin: Z-axis rotation (standard rotation)
    
    Returns:
        Frame with multi-axis spin
    """
    p = ease_in_out_quint(clamp01(progress))
    h, w = frame_a.shape[:2]
    
    # Select frame
    if p < 0.5:
        frame = frame_a
        local_progress = p * 2
    else:
        frame = frame_b
        local_progress = (p - 0.5) * 2
    
    result = frame.copy()
    
    # X-axis rotation (vertical flip effect)
    if x_spin != 0:
        x_angle = x_spin * p
        if abs(x_angle % 360 - 180) < 90:
            # Flip vertically when "backwards"
            result = cv2.flip(result, 0)
        
        # Simulate perspective compression
        x_scale = abs(np.cos(np.radians(x_angle)))
        if x_scale < 1.0:
            new_height = int(h * max(0.1, x_scale))
            result = cv2.resize(result, (w, new_height))
            # Pad to original size
            padded = np.zeros((h, w, 3), dtype=np.uint8)
            y_offset = (h - new_height) // 2
            padded[y_offset:y_offset + new_height] = result
            result = padded
    
    # Y-axis rotation (horizontal flip effect)
    if y_spin != 0:
        y_angle = y_spin * p
        if abs(y_angle % 360 - 180) < 90:
            # Flip horizontally when "backwards"
            result = cv2.flip(result, 1)
        
        # Simulate perspective compression
        y_scale = abs(np.cos(np.radians(y_angle)))
        if y_scale < 1.0:
            new_width = int(w * max(0.1, y_scale))
            result = cv2.resize(result, (new_width, h))
            # Pad to original size
            padded = np.zeros((h, w, 3), dtype=np.uint8)
            x_offset = (w - new_width) // 2
            padded[:, x_offset:x_offset + new_width] = result
            result = padded
    
    # Z-axis rotation (standard rotation)
    if z_spin != 0:
        z_angle = z_spin * p
        result = rotate(result, z_angle)
    
    return result


def spiral_spin(frame_a, frame_b, progress,
               spiral_tightness=3,
               max_radius_scale=2.0):
    """
    Spiral spin effect - rotation with expanding/contracting spiral
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        spiral_tightness: Number of spiral rotations
        max_radius_scale: Maximum zoom scale
    
    Returns:
        Frame with spiral spin effect
    """
    p = clamp01(progress)
    
    # Calculate spiral parameters
    angle = 360 * spiral_tightness * p
    
    # Radius changes in spiral pattern
    if p < 0.5:
        # Spiral out
        radius_scale = 1.0 + (max_radius_scale - 1.0) * (p * 2)
        frame = frame_a
    else:
        # Spiral in
        radius_scale = max_radius_scale - (max_radius_scale - 1.0) * ((p - 0.5) * 2)
        frame = frame_b
    
    # Apply rotation
    rotated = rotate(frame, angle)
    
    # Apply zoom
    result = zoom_image(rotated, radius_scale)
    
    # Add motion blur for smooth spiral
    if p > 0.1 and p < 0.9:
        # Create slight motion blur
        kernel_size = int(5 + 10 * np.sin(p * np.pi))
        if kernel_size % 2 == 0:
            kernel_size += 1
        result = cv2.GaussianBlur(result, (kernel_size, kernel_size), 0)
    
    return result


def turbulent_spin(frame_a, frame_b, progress,
                  turbulence_amount=20,
                  spin_speed=720):
    """
    Turbulent/chaotic spin with random perturbations
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        turbulence_amount: Amount of random turbulence
        spin_speed: Base spin speed in degrees
    
    Returns:
        Frame with turbulent spin
    """
    p = ease_in_out_quint(clamp01(progress))
    
    # Base rotation
    base_angle = spin_speed * p
    
    # Add turbulence
    turbulence = turbulence_amount * np.sin(p * np.pi)
    
    # Random perturbations
    noise_x = np.sin(p * 20) * turbulence
    noise_y = np.cos(p * 20) * turbulence
    angle = base_angle + noise_x
    
    # Select and rotate frame
    if p < 0.5:
        frame = frame_a
    else:
        frame = frame_b
    
    # Apply rotation with center offset for wobble
    h, w = frame.shape[:2]
    center = (w // 2 + int(noise_x), h // 2 + int(noise_y))
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    result = cv2.warpAffine(frame, M, (w, h))
    
    # Add slight zoom wobble
    zoom_wobble = 1.0 + 0.1 * np.sin(p * 10) * turbulence / turbulence_amount
    if zoom_wobble != 1.0:
        result = zoom_image(result, zoom_wobble)
    
    # Cross-fade at midpoint
    if 0.45 < p < 0.55:
        fade = (p - 0.45) / 0.1
        result = alpha_blend(
            rotate(frame_a, angle),
            rotate(frame_b, angle),
            fade
        )
    
    return result


def create_spin_sequence(frames_a, frames_b, duration_frames,
                        spin_type='standard',
                        **kwargs):
    """
    Create a sequence of frames for a spin transition
    
    Args:
        frames_a: List of frames from first clip
        frames_b: List of frames from second clip
        duration_frames: Number of frames for transition
        spin_type: 'standard', 'barrel_roll', 'multi_axis', 'spiral', 'turbulent'
        **kwargs: Additional arguments for spin function
    
    Returns:
        List of transition frames
    """
    transition_frames = []
    
    # Select spin function
    spin_functions = {
        'standard': spin,
        'barrel_roll': barrel_roll_spin,
        'multi_axis': multi_axis_spin,
        'spiral': spiral_spin,
        'turbulent': turbulent_spin
    }
    
    spin_func = spin_functions.get(spin_type, spin)
    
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
        result = spin_func(frame_a, frame_b, progress, **kwargs)
        transition_frames.append(result)
    
    return transition_frames