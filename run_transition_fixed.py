"""
Script to create transitions with BOTH complete videos preserved
Handles videos with different resolutions and frame rates
"""

try:
    from moviepy import VideoFileClip, VideoClip, concatenate_videoclips, CompositeVideoClip
except ImportError:
    from moviepy.editor import VideoFileClip, VideoClip, concatenate_videoclips, CompositeVideoClip

import numpy as np
import cv2
import transitions as T
from video_editor import TRANSITION_EFFECTS
import os


def resize_frame_to_match(frame, target_width, target_height):
    """Resize frame to match target dimensions"""
    return cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_LINEAR)


def create_transition_clip_matched(clip_a, clip_b, effect_name, duration, **kwargs):
    """
    Create a transition clip between two video clips with resolution matching
    
    Args:
        clip_a: First MoviePy VideoFileClip
        clip_b: Second MoviePy VideoFileClip
        effect_name: Name of transition effect
        duration: Duration of transition in seconds
        **kwargs: Additional parameters for the transition
    
    Returns:
        VideoClip with the transition
    """
    if effect_name not in TRANSITION_EFFECTS:
        raise ValueError(f"Unknown transition effect: {effect_name}")
    
    transition_func = TRANSITION_EFFECTS[effect_name]
    
    # Use the larger resolution as target
    target_w = max(clip_a.w, clip_b.w)
    target_h = max(clip_a.h, clip_b.h)
    fps = max(clip_a.fps, clip_b.fps)
    
    print(f"  Target resolution: {target_w}x{target_h}")
    print(f"  Target FPS: {fps}")
    
    def make_frame(t):
        """Generate a frame at time t"""
        progress = t / duration
        
        # Get frames from both clips
        # Frame A from the end of clip A
        frame_a = clip_a.get_frame(clip_a.duration - duration + t)
        # Frame B from the beginning of clip B
        frame_b = clip_b.get_frame(t)
        
        # Convert from RGB float (MoviePy) to BGR uint8 (OpenCV)
        frame_a_bgr = (frame_a * 255).astype(np.uint8)[:, :, ::-1]
        frame_b_bgr = (frame_b * 255).astype(np.uint8)[:, :, ::-1]
        
        # Resize frames to match target resolution if needed
        if frame_a_bgr.shape[:2] != (target_h, target_w):
            frame_a_bgr = resize_frame_to_match(frame_a_bgr, target_w, target_h)
        if frame_b_bgr.shape[:2] != (target_h, target_w):
            frame_b_bgr = resize_frame_to_match(frame_b_bgr, target_w, target_h)
        
        # Apply transition
        result_bgr = transition_func(frame_a_bgr, frame_b_bgr, progress, **kwargs)
        
        # Convert back to RGB float for MoviePy
        result_rgb = result_bgr[:, :, ::-1].astype(np.float64) / 255.0
        
        return result_rgb
    
    # Create transition clip
    transition_clip = VideoClip(make_frame, duration=duration)
    transition_clip.fps = fps
    
    # Handle audio crossfade
    if clip_a.audio and clip_b.audio:
        try:
            from moviepy.audio.fx.audio_fadein import audio_fadein
            from moviepy.audio.fx.audio_fadeout import audio_fadeout
        except ImportError:
            try:
                from moviepy.audio.fx.all import audio_fadein, audio_fadeout
            except:
                pass
        
        try:
            audio_a = clip_a.audio.subclipped(clip_a.duration - duration, clip_a.duration)
            audio_b = clip_b.audio.subclipped(0, duration)
            audio_a = audio_fadeout(audio_a, duration)
            audio_b = audio_fadein(audio_b, duration)
            transition_clip = transition_clip.set_audio(audio_b)
        except:
            print("  Warning: Could not process audio")
    
    return transition_clip


def apply_transition_complete_videos(video1_path, video2_path, output_path, 
                                    transition_name="ZoomIn", duration=0.75):
    """
    Apply transition between two videos while keeping both videos complete.
    Handles different resolutions and frame rates.
    
    Args:
        video1_path: Path to first video
        video2_path: Path to second video
        output_path: Output video path
        transition_name: Name of transition effect
        duration: Duration of transition in seconds
    """
    print(f"\n{'='*60}")
    print(f"Creating transition with complete videos")
    print(f"Video 1: {os.path.basename(video1_path)}")
    print(f"Video 2: {os.path.basename(video2_path)}")
    print(f"Transition: {transition_name}")
    print(f"Duration: {duration}s")
    print(f"{'='*60}\n")
    
    # Load videos
    print("Loading videos...")
    clip1 = VideoFileClip(video1_path)
    clip2 = VideoFileClip(video2_path)
    
    print(f"Video 1: {clip1.w}x{clip1.h} @ {clip1.fps}fps, duration: {clip1.duration:.2f}s")
    print(f"Video 2: {clip2.w}x{clip2.h} @ {clip2.fps}fps, duration: {clip2.duration:.2f}s")
    
    # Determine target resolution (use the larger one)
    target_w = max(clip1.w, clip2.w)
    target_h = max(clip1.h, clip2.h)
    
    # Resize clips if needed
    if clip1.w != target_w or clip1.h != target_h:
        print(f"Resizing Video 1 to {target_w}x{target_h}")
        clip1 = clip1.resized((target_w, target_h))
    
    if clip2.w != target_w or clip2.h != target_h:
        print(f"Resizing Video 2 to {target_w}x{target_h}")
        clip2 = clip2.resized((target_w, target_h))
    
    print(f"\nCreating transition overlay...")
    
    # Create the transition clip
    transition_clip = create_transition_clip_matched(
        clip1, clip2,
        transition_name,
        duration
    )
    
    # Build the complete video with transition
    print("Assembling final video...")
    
    # Part 1: Video 1 up to where transition starts
    part1 = clip1.subclipped(0, clip1.duration - duration)
    
    # Part 2: The transition
    part2 = transition_clip
    
    # Part 3: Video 2 after the transition
    part3 = clip2.subclipped(duration, clip2.duration)
    
    # Ensure all parts have the same resolution
    part3 = part3.resized((target_w, target_h)) if part3.w != target_w or part3.h != target_h else part3
    
    # Concatenate all parts
    final = concatenate_videoclips([part1, part2, part3], method="compose")
    
    total_duration = part1.duration + part2.duration + part3.duration
    print(f"\nFinal video composition:")
    print(f"  Video 1 portion: {part1.duration:.2f}s")
    print(f"  Transition: {part2.duration:.2f}s")
    print(f"  Video 2 portion: {part3.duration:.2f}s")
    print(f"  Total duration: {total_duration:.2f}s")
    
    # Write the output
    print(f"\nWriting to {output_path}...")
    final.write_videofile(
        output_path,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        ffmpeg_params=["-crf", "18", "-pix_fmt", "yuv420p"],
        threads=4
    )
    
    # Clean up
    clip1.close()
    clip2.close()
    final.close()
    
    print(f"\n✓ Success! Video saved to: {output_path}")
    print(f"  Resolution: {target_w}x{target_h}")
    print(f"  Total duration: {total_duration:.2f}s")
    print(f"\nBoth videos are COMPLETE in the output!")
    

def main():
    """Main function"""
    # Input videos
    video1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge1.mp4"
    video2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
    
    # Output folder
    output_folder = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\transition_outputs"
    
    # Create output folder if it doesn't exist
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        print(f"Created output folder: {output_folder}")
    
    # List of transitions to try
    transitions_to_try = [
        "ZoomIn",
        "Flash", 
        "SwipeLR",
        "Spin",
        "WhipPanLR"
    ]
    
    print("\n" + "="*60)
    print("CREATING TRANSITIONS WITH COMPLETE VIDEOS")
    print("="*60)
    print(f"\nWill create {len(transitions_to_try)} different transitions")
    print("Each output will contain BOTH complete videos with a transition between them")
    
    for i, transition in enumerate(transitions_to_try, 1):
        print(f"\n[{i}/{len(transitions_to_try)}] Creating {transition} transition...")
        
        output_file = os.path.join(output_folder, f"{transition.lower()}_complete.mp4")
        
        try:
            apply_transition_complete_videos(
                video1, video2,
                output_file,
                transition_name=transition,
                duration=0.75
            )
            print(f"✓ {transition} completed successfully!")
        except Exception as e:
            print(f"✗ {transition} failed: {e}")
    
    print("\n" + "="*60)
    print("ALL TRANSITIONS COMPLETED!")
    print(f"Check the output folder: {output_folder}")
    print("="*60)


if __name__ == "__main__":
    main()