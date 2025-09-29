"""
Create a single best quality transition video
"""

try:
    from moviepy import VideoFileClip, VideoClip, concatenate_videoclips
except ImportError:
    from moviepy.editor import VideoFileClip, VideoClip, concatenate_videoclips

import numpy as np
import cv2
import transitions as T
from video_editor import TRANSITION_EFFECTS
import os
import sys


def create_best_transition(clip_a, clip_b, effect_name, duration=1.5):
    """
    Create the best quality transition between two clips
    """
    if effect_name not in TRANSITION_EFFECTS:
        raise ValueError(f"Unknown transition effect: {effect_name}")
    
    transition_func = TRANSITION_EFFECTS[effect_name]
    
    # Use 1080p for quality
    target_w, target_h = 1920, 1080
    fps = 30
    
    def make_frame(t):
        """Generate a frame at time t during transition"""
        progress = t / duration
        
        # Get frames from overlapping portions
        frame_a_time = clip_a.duration - duration + t
        frame_b_time = t
        
        frame_a = clip_a.get_frame(frame_a_time)
        frame_b = clip_b.get_frame(frame_b_time)
        
        # Convert to OpenCV format
        frame_a_bgr = (frame_a * 255).astype(np.uint8)[:, :, ::-1]
        frame_b_bgr = (frame_b * 255).astype(np.uint8)[:, :, ::-1]
        
        # Resize to target resolution
        frame_a_bgr = cv2.resize(frame_a_bgr, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
        frame_b_bgr = cv2.resize(frame_b_bgr, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
        
        # Apply the transition effect
        result_bgr = transition_func(frame_a_bgr, frame_b_bgr, progress)
        
        # Convert back to MoviePy format
        result_rgb = result_bgr[:, :, ::-1].astype(np.float64) / 255.0
        
        return result_rgb
    
    transition_clip = VideoClip(make_frame, duration=duration)
    transition_clip.fps = fps
    
    return transition_clip


def main():
    # Get transition name from command line or use default
    if len(sys.argv) > 1:
        transition_name = sys.argv[1]
    else:
        transition_name = "SwipeLR"
    
    print("\n" + "="*60)
    print("CREATING BEST QUALITY TRANSITION")
    print("="*60)
    
    # Input videos
    video1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge1.mp4"
    video2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
    
    # Output
    output_folder = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\transition_outputs"
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    output_file = os.path.join(output_folder, f"BEST_{transition_name.lower()}.mp4")
    
    print(f"Transition: {transition_name}")
    print(f"Duration: 1.5 seconds")
    print(f"Output: {output_file}")
    print("-"*60)
    
    # Load videos
    print("Loading videos...")
    clip1 = VideoFileClip(video1)
    clip2 = VideoFileClip(video2)
    
    # Resize to 1080p
    print("Resizing to 1080p...")
    clip1_resized = clip1.resized((1920, 1080))
    clip2_resized = clip2.resized((1920, 1080))
    
    # Create transition
    print("Creating transition effect...")
    transition_clip = create_best_transition(
        clip1_resized, clip2_resized,
        transition_name,
        duration=1.5  # 1.5 seconds for good visibility
    )
    
    # Build video with overlap mode
    print("Building final video...")
    
    # Part 1: First video minus overlap
    part1 = clip1_resized.subclipped(0, clip1_resized.duration - 1.5)
    
    # Part 2: The transition
    part2 = transition_clip
    
    # Part 3: Second video after overlap
    part3 = clip2_resized.subclipped(1.5, clip2_resized.duration)
    
    # Concatenate
    final = concatenate_videoclips([part1, part2, part3], method="compose")
    
    print(f"\nComposition:")
    print(f"  Part 1 (Video 1): {part1.duration:.2f}s")
    print(f"  Transition: {part2.duration:.2f}s")
    print(f"  Part 3 (Video 2): {part3.duration:.2f}s")
    print(f"  Total: {final.duration:.2f}s")
    
    # Write high quality output
    print(f"\nWriting video...")
    final.write_videofile(
        output_file,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        ffmpeg_params=["-crf", "18"],  # High quality
        threads=4,
        fps=30
    )
    
    # Clean up
    clip1.close()
    clip2.close()
    final.close()
    
    print("\n" + "="*60)
    print("[SUCCESS] Best quality video created!")
    print(f"File: {output_file}")
    print("="*60)


if __name__ == "__main__":
    main()