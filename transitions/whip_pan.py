"""
Whip Pan Transition Effect
Fast horizontal/vertical panning with motion blur
Simulates quick camera movement between scenes
"""

import numpy as np
from .utils import (
    ease_in_out_quint, ease_camera_whip, ease_anticipation, clamp01, alpha_blend, 
    translate, multi_sample_blend, directional_kernel, physics_motion_blur,
    add_camera_shake, add_chromatic_aberration, add_vignetting,
    add_saccadic_masking, add_persistence_of_vision, temporal_smoothing, anti_alias_edges
)
import cv2


def enhanced_velocity_curve(t):
    """Enhanced velocity curve with anticipation, explosive acceleration, and overshoot"""
    if t < 0.2:
        # Anticipation: slight reverse motion
        return -0.05 * np.sin(t * np.pi / 0.2)
    elif t < 0.8:
        # Explosive acceleration (exponential curve)
        return np.power((t - 0.2) / 0.6, 1.8)
    else:
        # Overshoot and settle
        overshoot = 0.08 * np.sin((t - 0.8) / 0.2 * np.pi)
        return 1.0 + overshoot


def compute_velocity_at_time(t, strength):
    """Compute velocity magnitude at time t"""
    if t < 0.2:
        return 0.1 * strength  # Slow anticipation
    elif t < 0.8:
        # Peak velocity during main motion
        peak_t = (t - 0.2) / 0.6
        return strength * 2.5 * peak_t  # Up to 2.5x base strength
    else:
        # Deceleration
        return strength * 0.3 * (1.0 - (t - 0.8) / 0.2)


def add_rolling_shutter_effect(frame, velocity, direction):
    """Add rolling shutter simulation for fast motion"""
    if abs(velocity) < 1000:  # Only for fast motion (>1000px/sec)
        return frame
    
    h, w = frame.shape[:2]
    result = frame.copy()
    
    # Compute skew angle based on velocity
    skew_angle = min(1.5, abs(velocity) * 0.001)  # Max 1.5 degrees
    
    if direction in ['left_to_right', 'right_to_left']:
        # Horizontal pan: top-to-bottom scanning skew
        for y in range(h):
            scan_progress = y / h  # 0 to 1 from top to bottom
            horizontal_offset = int(skew_angle * scan_progress * w / 90)  # Convert angle to pixels
            
            if direction == 'left_to_right':
                horizontal_offset = -horizontal_offset
            
            # Apply horizontal shift to this scanline
            if abs(horizontal_offset) > 0:
                result[y] = np.roll(result[y], horizontal_offset, axis=0)
    
    elif direction in ['top_to_bottom', 'bottom_to_top']:
        # Vertical pan: left-to-right scanning skew
        for x in range(w):
            scan_progress = x / w
            vertical_offset = int(skew_angle * scan_progress * h / 90)
            
            if direction == 'top_to_bottom':
                vertical_offset = -vertical_offset
            
            # Apply vertical shift to this column
            if abs(vertical_offset) > 0:
                result[:, x] = np.roll(result[:, x], vertical_offset, axis=0)
    
    return result


def add_motion_induced_artifacts(frame, velocity, direction):
    """Add chromatic aberration and color fringing during peak velocity"""
    if abs(velocity) < 0.5:  # Only during significant motion
        return frame
    
    h, w = frame.shape[:2]
    result = frame.copy().astype(np.float32)
    
    # Chromatic aberration intensity based on velocity
    intensity = min(3, abs(velocity) * 2)  # Max 3px offset
    
    # Split into RGB channels
    b, g, r = cv2.split(result)
    
    # Direction-based channel displacement
    if direction in ['left_to_right', 'right_to_left']:
        # Horizontal displacement
        offset = int(intensity)
        if direction == 'left_to_right':
            r = np.roll(r, -offset, axis=1)  # Red lags
            b = np.roll(b, offset, axis=1)   # Blue leads
        else:
            r = np.roll(r, offset, axis=1)   # Red lags
            b = np.roll(b, -offset, axis=1)  # Blue leads
    else:
        # Vertical displacement
        offset = int(intensity)
        if direction == 'top_to_bottom':
            r = np.roll(r, -offset, axis=0)  # Red lags
            b = np.roll(b, offset, axis=0)   # Blue leads
        else:
            r = np.roll(r, offset, axis=0)   # Red lags
            b = np.roll(b, -offset, axis=0)  # Blue leads
    
    # Add motion-induced color fringing (magenta/green)
    fringe_intensity = abs(velocity) * 0.1
    if fringe_intensity > 0.05:
        # Add subtle color shift
        g *= (1.0 + fringe_intensity)  # Boost green
        r *= (1.0 + fringe_intensity * 0.5)  # Boost red slightly
    
    # Recombine channels
    result = cv2.merge([b, g, r])
    return np.clip(result, 0, 255).astype(np.uint8)


def add_lens_effects(frame, velocity):
    """Add barrel distortion and vignetting during fast motion"""
    if abs(velocity) < 0.3:
        return frame
    
    h, w = frame.shape[:2]
    result = frame.copy()
    
    # Barrel distortion during fast motion
    distortion_strength = min(0.15, abs(velocity) * 0.1)  # Max k1 = -0.15
    
    if distortion_strength > 0.02:
        # Create distortion map
        map_x = np.zeros((h, w), dtype=np.float32)
        map_y = np.zeros((h, w), dtype=np.float32)
        
        cx, cy = w // 2, h // 2
        
        for y in range(h):
            for x in range(w):
                # Normalize coordinates
                nx = (x - cx) / w
                ny = (y - cy) / h
                r2 = nx**2 + ny**2
                
                # Apply barrel distortion
                distortion = 1 + distortion_strength * r2
                
                map_x[y, x] = cx + nx * w * distortion
                map_y[y, x] = cy + ny * h * distortion
        
        # Apply distortion
        result = cv2.remap(result, map_x, map_y, cv2.INTER_LINEAR)
    
    # Edge vignetting during fast motion
    vignette_strength = min(0.2, abs(velocity) * 0.15)
    if vignette_strength > 0.05:
        result = add_vignetting(result, intensity=vignette_strength)
    
    # Lens breathing: slight zoom during fastest motion
    if abs(velocity) > 0.6:
        zoom_factor = 1.0 + 0.03 * abs(velocity)  # Up to 3% zoom
        scale_matrix = cv2.getRotationMatrix2D((w//2, h//2), 0, zoom_factor)
        result = cv2.warpAffine(result, scale_matrix, (w, h))
    
    return result
    
def add_perpendicular_shake(frame, velocity, direction, progress):
    """Add perpendicular camera shake using Perlin noise with frequency matching pan speed"""
    if abs(velocity) < 0.2:
        return frame
    
    h, w = frame.shape[:2]
    
    # Shake intensity: 0 at start → peak at 50% → 0 at end
    shake_envelope = 4 * progress * (1 - progress)  # Peak at 0.5
    shake_intensity = min(3, abs(velocity) * shake_envelope * 4)  # 2-3px max
    
    if shake_intensity < 0.5:
        return frame
    
    # Perlin noise simulation (simplified)
    # Use progress as time for noise function
    noise_freq = abs(velocity) * 10  # Higher velocity = higher frequency
    
    # Generate shake offsets perpendicular to pan direction
    if direction in ['left_to_right', 'right_to_left']:
        # Horizontal pan: shake vertically
        shake_x = 0
        shake_y = int(shake_intensity * np.sin(progress * noise_freq * 2 * np.pi))
    else:
        # Vertical pan: shake horizontally
        shake_x = int(shake_intensity * np.sin(progress * noise_freq * 2 * np.pi))
        shake_y = 0
    
    # Add secondary harmonic for more natural feel
    secondary_freq = noise_freq * 2.3  # Inharmonic ratio
    secondary_intensity = shake_intensity * 0.3
    
    if direction in ['left_to_right', 'right_to_left']:
        shake_y += int(secondary_intensity * np.sin(progress * secondary_freq * 2 * np.pi))
    else:
        shake_x += int(secondary_intensity * np.sin(progress * secondary_freq * 2 * np.pi))
    
    # Apply shake by translating frame
    if abs(shake_x) > 0 or abs(shake_y) > 0:
        M = np.float32([[1, 0, shake_x], [0, 1, shake_y]])
        result = cv2.warpAffine(frame, M, (w, h), borderMode=cv2.BORDER_REFLECT_101)
        return result
    
    return frame


def enhanced_motion_blur(frame, velocity_x, velocity_y, samples, blur_amount):
    """Enhanced multi-sample directional motion blur with gaussian weighting"""
    if blur_amount < 1:
        return frame
    
    h, w = frame.shape[:2]
    result = np.zeros_like(frame, dtype=np.float32)
    
    # Gaussian weights for samples
    weights = np.exp(-0.5 * ((np.arange(samples) - samples//2) / (samples/4))**2)
    weights /= weights.sum()
    
    # Sample along motion path
    for i in range(samples):
        # Offset from center sample
        sample_offset = (i - samples//2) / samples
        
        # Calculate displacement for this sample
        dx = int(velocity_x * sample_offset * blur_amount / 1000)
        dy = int(velocity_y * sample_offset * blur_amount / 1000)
        
        # Translate frame for this sample
        if abs(dx) > 0 or abs(dy) > 0:
            M = np.float32([[1, 0, dx], [0, 1, dy]])
            sample_frame = cv2.warpAffine(frame, M, (w, h))
        else:
            sample_frame = frame
        
        # Accumulate with gaussian weight
        result += sample_frame.astype(np.float32) * weights[i]
    
    return np.clip(result, 0, 255).astype(np.uint8)


def add_exposure_flickering(frame, velocity, progress):
    """Add subtle exposure flickering (±5% luminance) at peak speed"""
    if abs(velocity) < 0.5:
        return frame
    
    # Flickering intensity based on velocity
    flicker_intensity = min(0.05, abs(velocity) * 0.1)  # Max ±5%
    
    # Use progress to create flicker pattern
    flicker_freq = abs(velocity) * 15  # Higher velocity = more flickering
    flicker_amount = flicker_intensity * np.sin(progress * flicker_freq * 2 * np.pi)
    
    # Apply brightness adjustment
    brightness_factor = 1.0 + flicker_amount
    result = frame.astype(np.float32) * brightness_factor
    
    return np.clip(result, 0, 255).astype(np.uint8)


def add_directional_streak(frame, direction, intensity):
    """Add directional streak blur at peak velocity"""
    if intensity < 3:
        return frame
    
    h, w = frame.shape[:2]
    
    # Create directional kernel
    if direction in ['left_to_right', 'right_to_left']:
        # Horizontal streak
        kernel_size = min(31, int(intensity))
        if kernel_size % 2 == 0:
            kernel_size += 1
        kernel = np.zeros((1, kernel_size))
        kernel[0, :] = 1.0 / kernel_size
    else:
        # Vertical streak
        kernel_size = min(31, int(intensity))
        if kernel_size % 2 == 0:
            kernel_size += 1
        kernel = np.zeros((kernel_size, 1))
        kernel[:, 0] = 1.0 / kernel_size
    
    # Apply directional blur
    blurred = cv2.filter2D(frame, -1, kernel)
    
    # Blend with original (50% strength for subtle effect)
    return cv2.addWeighted(frame, 0.5, blurred, 0.5, 0)


def compute_adaptive_duration(base_duration, speed='medium'):
    """
    Implement velocity-based timing: faster pans = shorter duration
    
    Args:
        base_duration: Base duration in seconds
        speed: 'slow', 'medium', 'fast', 'extreme'
    
    Returns:
        Adjusted duration based on speed
    """
    speed_multipliers = {
        'slow': 1.5,      # 50% longer
        'medium': 1.0,    # Base duration
        'fast': 0.7,      # 30% shorter
        'extreme': 0.4    # 60% shorter (very snappy)
    }
    
    return base_duration * speed_multipliers.get(speed, 1.0)


def whip_pan(frame_a, frame_b, progress,
             direction='left_to_right', 
             strength=1.5, 
             speed='medium',
             blur_samples=15,
             blur_intensity=150.0,
             camera_shake=True,
             chromatic_aberration=True,
             shutter_angle=180,
             protect_faces=False):
    """
    Create a cinematic whip pan transition with physics-based motion
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        direction: Pan direction ('left_to_right', 'right_to_left', 
                  'top_to_bottom', 'bottom_to_top')
        strength: How far to pan (multiplier of frame dimension)
        speed: Speed setting ('slow', 'medium', 'fast', 'extreme')
        blur_samples: Number of samples for motion blur (7-15)
        blur_intensity: Maximum blur length in pixels
        camera_shake: Add realistic camera shake
        chromatic_aberration: Add lens chromatic aberration
        shutter_angle: Camera shutter angle in degrees (default 180°)
        protect_faces: Reduce blur on detected faces
    
    Returns:
        Blended frame with cinematic whip pan effect
    """
    # Adjust strength based on speed setting for velocity-based timing
    speed_strength_multipliers = {
        'slow': 0.8,      # Gentler motion
        'medium': 1.0,    # Standard
        'fast': 1.3,      # More aggressive
        'extreme': 1.8    # Very aggressive
    }
    
    adjusted_strength = strength * speed_strength_multipliers.get(speed, 1.0)
    # Enhanced velocity curve with anticipation, acceleration, and overshoot
    p = enhanced_velocity_curve(clamp01(progress))
    velocity = compute_velocity_at_time(clamp01(progress), adjusted_strength)
    h, w = frame_a.shape[:2]
    
    # Calculate motion vectors and velocity with enhanced physics
    if direction in ('left_to_right', 'lr'):
        velocity_x = w * adjusted_strength * 60 * velocity  # Enhanced velocity calculation
        velocity_y = 0
        dx_base = int(w * adjusted_strength * p)
        dy_base = 0
        motion_direction = 'horizontal'
    elif direction in ('right_to_left', 'rl'):
        velocity_x = -w * adjusted_strength * 60 * velocity
        velocity_y = 0
        dx_base = -int(w * adjusted_strength * p)
        dy_base = 0
        motion_direction = 'horizontal'
    elif direction in ('top_to_bottom', 'tb'):
        velocity_x = 0
        velocity_y = h * adjusted_strength * 60 * velocity
        dx_base = 0
        dy_base = int(h * adjusted_strength * p)
        motion_direction = 'vertical'
    elif direction in ('bottom_to_top', 'bt'):
        velocity_x = 0
        velocity_y = -h * adjusted_strength * 60 * velocity
        dx_base = 0
        dy_base = -int(h * adjusted_strength * p)
        motion_direction = 'vertical'
    else:
        velocity_x = w * adjusted_strength * 60 * velocity
        velocity_y = 0
        dx_base = int(w * adjusted_strength * p)
        dy_base = 0
        motion_direction = 'horizontal'
    
    # Calculate current velocity based on easing curve derivative
    dp_dt = 0.01  # Small delta for derivative calculation
    current_velocity_factor = abs(ease_camera_whip(min(1.0, progress + dp_dt)) - p) / dp_dt
    current_vel_x = velocity_x * current_velocity_factor
    current_vel_y = velocity_y * current_velocity_factor
    
    # Determine which phase we're in
    is_first_half = progress < 0.5
    
    if is_first_half:
        # Accelerating phase - frame A moves out with physics-based blur
        local_progress = progress * 2  # 0 to 1 for first half
        
        # Calculate displacement
        dx = int(dx_base * p)
        dy = int(dy_base * p)
        
        # Enhanced multi-sample directional motion blur (simplified)
        motion_magnitude = np.sqrt(velocity_x**2 + velocity_y**2)
        
        # Motion blur intensity based on velocity and shutter angle
        blur_amount = motion_magnitude * (shutter_angle / 360) / 60
        blur_amount = min(blur_intensity, blur_amount)
        
        # Use physics motion blur (existing function) with enhancements
        if blur_amount > 3:
            blurred_a = physics_motion_blur(
                frame_a, current_vel_x, current_vel_y, frame_rate=24, samples=min(blur_samples, 10)
            )
        else:
            blurred_a = frame_a.copy()
        
        # Ensure blurred_a is valid
        if blurred_a is None:
            blurred_a = frame_a.copy()
        
        # Translate the blurred frame first to initialize result
        result = translate(blurred_a, -dx, -dy)
        
        # Add perpendicular camera shake with Perlin noise
        if camera_shake and velocity > 0.2:
            result = add_perpendicular_shake(result, velocity, direction, progress)
        
        # Add rolling shutter effect for fast motion
        if abs(velocity) > 0.6:
            result = add_rolling_shutter_effect(result, velocity_x, direction)
        
        # Add lens effects (distortion, vignetting, breathing)
        if abs(velocity) > 0.3:
            result = add_lens_effects(result, velocity)
        
        # Add motion-induced artifacts (chromatic aberration, color fringing)
        if abs(velocity) > 0.4:
            result = add_motion_induced_artifacts(result, velocity, direction)
        
        # Add exposure flickering during peak velocity
        if abs(velocity) > 0.5:
            result = add_exposure_flickering(result, velocity, progress)
        
        # Remove old chromatic aberration (now handled in motion_induced_artifacts)
        
        # Add slight vignetting during motion
        if current_velocity_factor > 0.4:
            vignette_intensity = min(0.2, (current_velocity_factor - 0.4) * 0.5)
            result = add_vignetting(result, intensity=vignette_intensity)
        
        # TIER 2: Add saccadic masking during very fast motion
        if current_velocity_factor > 0.6:
            result = add_saccadic_masking(result, current_velocity_factor, mask_strength=0.25)
        
        # TIER 2: Anti-alias moving edges
        result = anti_alias_edges(result, edge_threshold=60, smooth_radius=1)
        
        # TIER 2: Store for temporal smoothing (persistence of vision)
        if hasattr(whip_pan, '_prev_frame_a'):
            result = add_persistence_of_vision(result, whip_pan._prev_frame_a, persistence_factor=0.12)
        whip_pan._prev_frame_a = result.copy()
        
        return result
    
    else:
        # Decelerating phase - frame B moves in
        local_progress = (progress - 0.5) * 2  # 0 to 1 for second half
        
        # Calculate displacement (moving toward final position)
        reverse_progress = 1.0 - p
        dx = int(dx_base * reverse_progress)
        dy = int(dy_base * reverse_progress)
        
        # Simplified motion blur for deceleration phase
        blur_factor = max(0.3, current_velocity_factor)  # Minimum blur factor
        
        # Use physics motion blur (existing function)
        blurred_b = physics_motion_blur(
            frame_b, current_vel_x * blur_factor, current_vel_y * blur_factor, 
            frame_rate=24, samples=min(blur_samples - 2, 8)
        )
        
        # Ensure blurred_b is valid
        if blurred_b is None:
            blurred_b = frame_b.copy()
        
        # Add perpendicular camera shake (diminishing)
        if camera_shake and current_velocity_factor > 0.2:
            blurred_b = add_perpendicular_shake(blurred_b, current_velocity_factor, direction, progress)
        
        # Add rolling shutter effect (diminishing)
        if current_velocity_factor > 0.5:
            blurred_b = add_rolling_shutter_effect(blurred_b, current_vel_x, direction)
        
        # Add lens effects (diminishing)
        if current_velocity_factor > 0.3:
            blurred_b = add_lens_effects(blurred_b, current_velocity_factor)
        
        # Add motion-induced artifacts (diminishing)
        if current_velocity_factor > 0.3:
            blurred_b = add_motion_induced_artifacts(blurred_b, current_velocity_factor, direction)
        
        # Add exposure flickering (diminishing)
        if current_velocity_factor > 0.4:
            blurred_b = add_exposure_flickering(blurred_b, current_velocity_factor, progress)
        
        # Remove old chromatic aberration (now handled in motion_induced_artifacts)
        
        # Translate the blurred frame
        result = translate(blurred_b, dx, dy)
        
        # Add slight vignetting during motion
        if current_velocity_factor > 0.3:
            vignette_intensity = min(0.15, (current_velocity_factor - 0.3) * 0.4)
            result = add_vignetting(result, vignette_intensity)
        
        # TIER 2: Add saccadic masking during fast motion (diminishing)
        if current_velocity_factor > 0.4:
            result = add_saccadic_masking(result, current_velocity_factor, mask_strength=0.2)
        
        # TIER 2: Anti-alias moving edges
        result = anti_alias_edges(result, edge_threshold=60, smooth_radius=1)
        
        # TIER 2: Store for temporal smoothing (persistence of vision)
        if hasattr(whip_pan, '_prev_frame_b'):
            result = add_persistence_of_vision(result, whip_pan._prev_frame_b, persistence_factor=0.1)
        whip_pan._prev_frame_b = result.copy()
        
        return result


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