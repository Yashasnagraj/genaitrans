"""
Base utilities for video transitions
Common functions for easing, blending, and image transformations
"""

import math
import numpy as np
import cv2


# ========== EASING FUNCTIONS ==========
def ease_in_cubic(p):
    """Cubic ease-in: slow start, accelerating"""
    return p * p * p


def ease_out_cubic(p):
    """Cubic ease-out: fast start, decelerating"""
    return 1 - pow(1 - p, 3)


def ease_in_out_cubic(p):
    """Cubic ease-in-out: slow start and end, fast middle"""
    return 4 * p * p * p if p < 0.5 else 1 - pow(-2 * p + 2, 3) / 2


def ease_in_quint(p):
    """Quintic ease-in: very slow start, sharp acceleration"""
    return p ** 5


def ease_out_quint(p):
    """Quintic ease-out: sharp start, very slow end"""
    return 1 - pow(1 - p, 5)


def ease_in_out_quint(p):
    """Quintic ease-in-out: very slow start and end, very fast middle"""
    return 16 * p ** 5 if p < 0.5 else 1 - pow(-2 * p + 2, 5) / 2


def clamp01(x):
    """Clamp value between 0 and 1"""
    return max(0.0, min(1.0, float(x)))


# ========== BLENDING FUNCTIONS ==========
def alpha_blend(a, b, alpha):
    """
    Blend two images with alpha transparency
    Args:
        a: First image (numpy array)
        b: Second image (numpy array)
        alpha: Blend factor (0=all a, 1=all b) or HxW mask
    Returns:
        Blended image
    """
    if np.isscalar(alpha):
        return cv2.addWeighted(a, 1 - alpha, b, alpha, 0)
    
    # Handle 2D mask
    if alpha.ndim == 2:
        alpha = alpha[..., None]
    
    alpha = alpha.astype(np.float32)
    result = (a.astype(np.float32) * (1 - alpha) + 
              b.astype(np.float32) * alpha)
    return result.clip(0, 255).astype(np.uint8)


def multi_sample_blend(samples):
    """
    Average multiple images together
    Used for motion blur effects
    """
    if not samples:
        return None
    
    acc = np.zeros_like(samples[0], dtype=np.float32)
    w = 1.0 / len(samples)
    for s in samples:
        acc += s.astype(np.float32) * w
    return acc.clip(0, 255).astype(np.uint8)


# ========== GEOMETRIC TRANSFORMATIONS ==========
def translate(img, tx, ty):
    """
    Translate image by (tx, ty) pixels
    Uses border replication for out-of-bounds areas
    """
    h, w = img.shape[:2]
    M = np.float32([[1, 0, tx], [0, 1, ty]])
    return cv2.warpAffine(img, M, (w, h), 
                         flags=cv2.INTER_LINEAR, 
                         borderMode=cv2.BORDER_REPLICATE)


def rotate(img, angle_deg, scale=1.0):
    """
    Rotate image around center by angle_deg degrees
    Optional scale factor for simultaneous zoom
    """
    h, w = img.shape[:2]
    center = (w / 2, h / 2)
    M = cv2.getRotationMatrix2D(center, angle_deg, scale)
    return cv2.warpAffine(img, M, (w, h), 
                         flags=cv2.INTER_LINEAR, 
                         borderMode=cv2.BORDER_REPLICATE)


def zoom(img, factor):
    """
    Zoom image by factor, center-cropped to original size
    factor > 1: zoom in, factor < 1: zoom out
    """
    h, w = img.shape[:2]
    nh, nw = int(h * factor), int(w * factor)
    
    # Resize image
    z = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    
    # Center crop/pad back to original size
    if factor > 1:
        # Crop center
        top = max(0, (nh - h) // 2)
        left = max(0, (nw - w) // 2)
        z = z[top:top + h, left:left + w]
    
    # Ensure output matches input size
    if z.shape[0] != h or z.shape[1] != w:
        canvas = np.zeros_like(img)
        ch, cw = z.shape[:2]
        y_off = (h - ch) // 2
        x_off = (w - cw) // 2
        canvas[y_off:y_off + ch, x_off:x_off + cw] = z
        z = canvas
    
    return z


# ========== BLUR KERNELS ==========
def directional_kernel(length, angle_deg):
    """
    Create a line-shaped normalized kernel for motion blur at angle
    """
    if length < 1:
        return np.array([[1.0]], np.float32)
    
    rad = math.radians(angle_deg)
    dx, dy = math.cos(rad), math.sin(rad)
    L = max(1, int(length))
    
    # Create kernel
    k = np.zeros((L, L), np.float32)
    cx = cy = (L - 1) / 2
    
    # Draw a line across the kernel
    for i in range(L):
        x = int(round(cx + (i - cx) * dx))
        y = int(round(cy + (i - cy) * dy))
        if 0 <= y < L and 0 <= x < L:
            k[y, x] = 1.0
    
    # Smooth the kernel
    k = cv2.GaussianBlur(k, (0, 0), sigmaX=L / 12, sigmaY=L / 12)
    
    # Normalize
    k_sum = k.sum()
    if k_sum != 0:
        k /= k_sum
    
    return k


def radial_blur_kernel(size, intensity):
    """
    Create a radial blur kernel
    """
    k = np.zeros((size, size), np.float32)
    center = (size - 1) / 2
    
    for y in range(size):
        for x in range(size):
            dist = np.sqrt((x - center) ** 2 + (y - center) ** 2)
            k[y, x] = np.exp(-dist / (intensity + 1e-6))
    
    # Normalize
    k /= k.sum()
    return k


# ========== UTILITY FUNCTIONS ==========
def ensure_same_size(img1, img2):
    """
    Ensure two images have the same dimensions
    Resizes img2 to match img1 if different
    """
    h1, w1 = img1.shape[:2]
    h2, w2 = img2.shape[:2]
    
    if h1 != h2 or w1 != w2:
        return cv2.resize(img2, (w1, h1), interpolation=cv2.INTER_LINEAR)
    return img2


def create_gradient_mask(width, height, direction='horizontal', inverse=False):
    """
    Create a gradient mask for transitions
    """
    if direction == 'horizontal':
        mask = np.linspace(0, 1, width, dtype=np.float32)
        mask = np.tile(mask, (height, 1))
    elif direction == 'vertical':
        mask = np.linspace(0, 1, height, dtype=np.float32)
        mask = np.tile(mask.reshape(-1, 1), (1, width))
    elif direction == 'radial':
        center_x, center_y = width / 2, height / 2
        y, x = np.ogrid[:height, :width]
        dist = np.sqrt((x - center_x) ** 2 + (y - center_y) ** 2)
        max_dist = np.sqrt(center_x ** 2 + center_y ** 2)
        mask = dist / max_dist
    else:
        mask = np.ones((height, width), dtype=np.float32)
    
    if inverse:
        mask = 1.0 - mask
    
    return mask


def apply_vignette(img, strength=0.5):
    """
    Apply vignette effect to darken edges
    """
    h, w = img.shape[:2]
    mask = create_gradient_mask(w, h, 'radial', inverse=True)
    mask = np.power(mask, strength)
    mask = np.stack([mask] * 3, axis=-1)
    
    return (img.astype(np.float32) * mask).clip(0, 255).astype(np.uint8)