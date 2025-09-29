"""
Swipe/Push/Slide Transition Effect
One frame pushes the other off screen in various directions
Classic transition used in many video editors
"""

import numpy as np
import cv2
from .utils import (
    ease_in_out_cubic, ease_out_cubic, clamp01,
    alpha_blend, translate, create_gradient_mask
)


def swipe(frame_a, frame_b, progress,
          direction='left_to_right',
          ease_type='cubic',
          edge_blur=0):
    """
    Create a swipe/push transition between two frames
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        direction: Swipe direction ('left_to_right', 'right_to_left',
                  'top_to_bottom', 'bottom_to_top')
        ease_type: Easing function ('linear', 'cubic', 'bounce')
        edge_blur: Pixels to blur at the edge (0 = hard edge)
    
    Returns:
        Blended frame with swipe effect
    """
    # Apply easing
    if ease_type == 'linear':
        p = clamp01(progress)
    elif ease_type == 'cubic':
        p = ease_in_out_cubic(clamp01(progress))
    elif ease_type == 'bounce':
        p = clamp01(progress)
        # Add slight bounce at the end
        if p > 0.7:
            bounce = np.sin((p - 0.7) * 10) * 0.02 * (1 - p)
            p = p + bounce
    else:
        p = ease_in_out_cubic(clamp01(progress))
    
    h, w = frame_a.shape[:2]
    
    # Calculate displacement based on direction
    if direction in ('left_to_right', 'lr'):
        tx_a = int(w * p)
        ty_a = 0
        tx_b = int(-w * (1 - p))
        ty_b = 0
    elif direction in ('right_to_left', 'rl'):
        tx_a = -int(w * p)
        ty_a = 0
        tx_b = int(w * (1 - p))
        ty_b = 0
    elif direction in ('top_to_bottom', 'tb'):
        tx_a = 0
        ty_a = int(h * p)
        tx_b = 0
        ty_b = -int(h * (1 - p))
    elif direction in ('bottom_to_top', 'bt'):
        tx_a = 0
        ty_a = -int(h * p)
        tx_b = 0
        ty_b = int(h * (1 - p))
    else:
        # Default to left-to-right
        tx_a = int(w * p)
        ty_a = 0
        tx_b = -int(w * (1 - p))
        ty_b = 0
    
    # Translate both frames
    frame_a_moved = translate(frame_a, tx_a, ty_a)
    frame_b_moved = translate(frame_b, tx_b, ty_b)
    
    # Create result canvas
    result = np.zeros_like(frame_a)
    
    # Determine which parts of each frame are visible
    if direction in ('left_to_right', 'lr'):
        if tx_a < w:
            result[:, :w-tx_a] = frame_a_moved[:, :w-tx_a]
        if tx_b + w > 0:
            result[:, max(0, w-tx_a):] = frame_b_moved[:, max(0, w-tx_a):]
    
    elif direction in ('right_to_left', 'rl'):
        if abs(tx_a) < w:
            result[:, abs(tx_a):] = frame_a_moved[:, abs(tx_a):]
        if tx_b < 0:
            result[:, :min(w, abs(tx_a))] = frame_b_moved[:, :min(w, abs(tx_a))]
    
    elif direction in ('top_to_bottom', 'tb'):
        if ty_a < h:
            result[:h-ty_a, :] = frame_a_moved[:h-ty_a, :]
        if ty_b + h > 0:
            result[max(0, h-ty_a):, :] = frame_b_moved[max(0, h-ty_a):, :]
    
    elif direction in ('bottom_to_top', 'bt'):
        if abs(ty_a) < h:
            result[abs(ty_a):, :] = frame_a_moved[abs(ty_a):, :]
        if ty_b < 0:
            result[:min(h, abs(ty_a)), :] = frame_b_moved[:min(h, abs(ty_a)), :]
    
    # Apply edge blur if requested
    if edge_blur > 0:
        result = cv2.GaussianBlur(result, (0, 0), edge_blur)
    
    return result


def diagonal_swipe(frame_a, frame_b, progress,
                   angle=45,
                   ease_type='cubic'):
    """
    Diagonal swipe transition at any angle
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        angle: Angle in degrees (0 = horizontal, 90 = vertical)
        ease_type: Easing function
    
    Returns:
        Frame with diagonal swipe
    """
    import math
    
    # Apply easing
    if ease_type == 'cubic':
        p = ease_in_out_cubic(clamp01(progress))
    else:
        p = clamp01(progress)
    
    h, w = frame_a.shape[:2]
    
    # Calculate diagonal displacement
    angle_rad = math.radians(angle)
    
    # Maximum displacement needed
    max_dist = np.sqrt(w**2 + h**2)
    current_dist = max_dist * p
    
    # Calculate x and y components
    tx = int(current_dist * math.cos(angle_rad))
    ty = int(current_dist * math.sin(angle_rad))
    
    # Create mask for diagonal wipe
    mask = np.zeros((h, w), dtype=np.float32)
    
    # Calculate line position
    for y in range(h):
        for x in range(w):
            # Distance from point to diagonal line
            dist_from_line = (x * math.cos(angle_rad) + 
                            y * math.sin(angle_rad))
            threshold = current_dist
            
            if dist_from_line < threshold:
                mask[y, x] = 1.0
            elif dist_from_line < threshold + 20:  # Soft edge
                mask[y, x] = 1.0 - (dist_from_line - threshold) / 20.0
    
    # Apply mask to blend frames
    result = alpha_blend(frame_a, frame_b, mask)
    
    return result


def curtain_swipe(frame_a, frame_b, progress,
                  direction='horizontal',
                  split_count=2):
    """
    Curtain-style swipe with multiple panels
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        direction: 'horizontal' or 'vertical'
        split_count: Number of curtain panels
    
    Returns:
        Frame with curtain swipe effect
    """
    p = ease_in_out_cubic(clamp01(progress))
    h, w = frame_a.shape[:2]
    
    result = frame_a.copy()
    
    if direction == 'horizontal':
        panel_width = w // split_count
        
        for i in range(split_count):
            # Alternate direction for each panel
            if i % 2 == 0:
                # Move right
                start_x = i * panel_width
                end_x = min(start_x + panel_width, w)
                reveal_width = int((end_x - start_x) * p)
                
                if reveal_width > 0:
                    result[:, start_x:start_x + reveal_width] = \
                        frame_b[:, start_x:start_x + reveal_width]
            else:
                # Move left
                start_x = i * panel_width
                end_x = min(start_x + panel_width, w)
                reveal_width = int((end_x - start_x) * p)
                
                if reveal_width > 0:
                    result[:, end_x - reveal_width:end_x] = \
                        frame_b[:, end_x - reveal_width:end_x]
    
    elif direction == 'vertical':
        panel_height = h // split_count
        
        for i in range(split_count):
            # Alternate direction for each panel
            if i % 2 == 0:
                # Move down
                start_y = i * panel_height
                end_y = min(start_y + panel_height, h)
                reveal_height = int((end_y - start_y) * p)
                
                if reveal_height > 0:
                    result[start_y:start_y + reveal_height, :] = \
                        frame_b[start_y:start_y + reveal_height, :]
            else:
                # Move up
                start_y = i * panel_height
                end_y = min(start_y + panel_height, h)
                reveal_height = int((end_y - start_y) * p)
                
                if reveal_height > 0:
                    result[end_y - reveal_height:end_y, :] = \
                        frame_b[end_y - reveal_height:end_y, :]
    
    return result


def iris_swipe(frame_a, frame_b, progress,
               shape='circle',
               center=None):
    """
    Iris wipe transition (expanding shape reveals next frame)
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        shape: 'circle', 'rectangle', 'diamond'
        center: Center point tuple (x, y) or None for frame center
    
    Returns:
        Frame with iris wipe effect
    """
    p = ease_in_out_cubic(clamp01(progress))
    h, w = frame_a.shape[:2]
    
    # Set center point
    if center is None:
        cx, cy = w // 2, h // 2
    else:
        cx, cy = center
    
    # Create mask
    mask = np.zeros((h, w), dtype=np.float32)
    
    if shape == 'circle':
        # Maximum radius to cover entire frame
        max_radius = np.sqrt((max(cx, w - cx))**2 + (max(cy, h - cy))**2)
        current_radius = max_radius * p
        
        # Create circular mask
        y, x = np.ogrid[:h, :w]
        dist = np.sqrt((x - cx)**2 + (y - cy)**2)
        mask[dist <= current_radius] = 1.0
        
        # Soft edge
        edge_width = 10
        mask[(dist > current_radius) & (dist < current_radius + edge_width)] = \
            1.0 - (dist[(dist > current_radius) & (dist < current_radius + edge_width)] - current_radius) / edge_width
    
    elif shape == 'rectangle':
        # Expanding rectangle
        max_size = max(w, h)
        current_width = int(max_size * p)
        current_height = int(max_size * p)
        
        x1 = max(0, cx - current_width // 2)
        x2 = min(w, cx + current_width // 2)
        y1 = max(0, cy - current_height // 2)
        y2 = min(h, cy + current_height // 2)
        
        mask[y1:y2, x1:x2] = 1.0
    
    elif shape == 'diamond':
        # Diamond shape
        max_size = max(w, h)
        current_size = max_size * p
        
        for y in range(h):
            for x in range(w):
                # Manhattan distance for diamond shape
                dist = abs(x - cx) + abs(y - cy)
                if dist <= current_size:
                    mask[y, x] = 1.0
                elif dist < current_size + 10:
                    mask[y, x] = 1.0 - (dist - current_size) / 10
    
    # Apply mask to blend frames
    result = alpha_blend(frame_a, frame_b, mask)
    
    return result


def create_swipe_sequence(frames_a, frames_b, duration_frames,
                         swipe_type='standard',
                         direction='left_to_right',
                         **kwargs):
    """
    Create a sequence of frames for a swipe transition
    
    Args:
        frames_a: List of frames from first clip
        frames_b: List of frames from second clip
        duration_frames: Number of frames for transition
        swipe_type: 'standard', 'diagonal', 'curtain', 'iris'
        direction: Direction of swipe
        **kwargs: Additional arguments for swipe function
    
    Returns:
        List of transition frames
    """
    transition_frames = []
    
    # Select swipe function
    swipe_functions = {
        'standard': swipe,
        'diagonal': diagonal_swipe,
        'curtain': curtain_swipe,
        'iris': iris_swipe
    }
    
    swipe_func = swipe_functions.get(swipe_type, swipe)
    
    # Use last frame of A and first frame of B for transition
    frame_a = frames_a[-1] if frames_a else None
    frame_b = frames_b[0] if frames_b else None
    
    if frame_a is None or frame_b is None:
        return []
    
    for i in range(duration_frames):
        progress = i / (duration_frames - 1)
        
        # Apply transition
        if swipe_type == 'standard':
            result = swipe_func(frame_a, frame_b, progress, direction, **kwargs)
        else:
            result = swipe_func(frame_a, frame_b, progress, **kwargs)
        
        transition_frames.append(result)
    
    return transition_frames