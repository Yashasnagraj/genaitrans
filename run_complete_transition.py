"""
Script to create transitions with BOTH complete videos preserved
The transition overlaps the end of video1 with the beginning of video2
"""

try:
    from moviepy import VideoFileClip, VideoClip, concatenate_videoclips, CompositeVideoClip
except ImportError:
    try:
        from moviepy.editor import VideoFileClip, VideoClip, concatenate_videoclips, CompositeVideoClip
    except ImportError:
        import moviepy
        from moviepy.video.io.VideoFileClip import VideoFileClip
        from moviepy.video.VideoClip import VideoClip
        from moviepy.video.compositing.concatenate import concatenate_videoclips
        from moviepy.video.compositing.CompositeVideoClip import CompositeVideoClip

import numpy as np
import transitions as T
from video_editor import TRANSITION_EFFECTS, create_transition_clip
import os


def apply_transition_with_complete_videos(video1_path, video2_path, output_path, 
                                         transition_name="ZoomIn", duration=0.75):
    """
    Apply transition between two videos while keeping both videos complete.
    The transition happens as an overlay at the junction point.
    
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
    
    print(f"Video 1 duration: {clip1.duration:.2f}s")
    print(f"Video 2 duration: {clip2.duration:.2f}s")
    
    # Create three segments:
    # 1. Complete first video (no trimming)
    # 2. Transition overlay (overlapping both videos)
    # 3. Complete second video (no trimming)
    
    # The transition will overlay the end of video1 with the beginning of video2
    # Total duration = video1 + video2 (transition creates an overlap, not extra time)
    
    print(f"\nCreating transition overlay...")
    
    # Create the transition clip that overlaps
    transition_clip = create_transition_clip(
        clip1, clip2,
        transition_name,
        duration
    )
    
    # Position the transition at the end of clip1
    transition_start = clip1.duration - duration
    transition_clip = transition_clip.set_start(transition_start)
    
    # Create the final composition
    # Method 1: Using concatenation with proper timing
    print("Assembling final video...")
    
    # First part: entire video1 up to where transition starts
    part1 = clip1.subclipped(0, transition_start)
    
    # Second part: the transition itself
    part2 = transition_clip
    
    # Third part: entire video2 after the transition
    part3 = clip2.subclipped(duration, clip2.duration)
    
    # Concatenate all parts
    final = concatenate_videoclips([part1, part2, part3], method="compose")
    
    total_duration = part1.duration + part2.duration + part3.duration
    print(f"\nFinal video duration: {total_duration:.2f}s")
    print(f"  Video 1 portion: {part1.duration:.2f}s")
    print(f"  Transition: {part2.duration:.2f}s")
    print(f"  Video 2 portion: {part3.duration:.2f}s")
    
    # Write the output
    print(f"\nWriting to {output_path}...")
    final.write_videofile(
        output_path,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        ffmpeg_params=["-crf", "18", "-pix_fmt", "yuv420p"]
    )
    
    # Clean up
    clip1.close()
    clip2.close()
    final.close()
    
    print(f"\n✓ Success! Video saved to: {output_path}")
    print(f"  Total duration: {total_duration:.2f}s")
    

def apply_all_transitions_complete(video1_path, video2_path, output_folder, duration=0.75):
    """
    Apply all transitions while keeping both videos complete
    """
    # Create output folder
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    # Get list of main transitions (not all variations)
    main_transitions = ["WhipPanLR", "Flash", "SwipeLR", "ZoomIn", 
                       "EdgeGlitch", "Spin", "DirectionalBlur"]
    
    print(f"\nApplying {len(main_transitions)} transitions with complete videos")
    
    successful = []
    failed = []
    
    for i, transition_name in enumerate(main_transitions, 1):
        output_file = os.path.join(output_folder, f"{transition_name.lower()}_complete.mp4")
        
        print(f"\n[{i}/{len(main_transitions)}] Processing: {transition_name}")
        
        try:
            apply_transition_with_complete_videos(
                video1_path, video2_path, 
                output_file,
                transition_name,
                duration
            )
            successful.append(transition_name)
        except Exception as e:
            failed.append((transition_name, str(e)))
            print(f"  [FAILED] Error: {e}")
    
    # Summary
    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"Successful: {len(successful)}/{len(main_transitions)}")
    if failed:
        print(f"Failed: {failed}")
    

def main():
    """Main function"""
    # Input videos
    video1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge1.mp4"
    video2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
    
    # Output folder
    output_folder = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\transition_outputs"
    
    # Single transition example with complete videos
    print("\n" + "="*60)
    print("CREATING TRANSITION WITH COMPLETE VIDEOS")
    print("="*60)
    
    # Create a single transition first as example
    single_output = os.path.join(output_folder, "zoom_complete_videos.mp4")
    apply_transition_with_complete_videos(
        video1, video2,
        single_output,
        transition_name="ZoomIn",
        duration=0.75
    )
    
    # Optionally create all transitions
    print("\n" + "="*60)
    print("CREATING ALL TRANSITIONS WITH COMPLETE VIDEOS")
    print("="*60)
    
    response = input("\nDo you want to create all transitions? (y/n): ")
    if response.lower() == 'y':
        apply_all_transitions_complete(video1, video2, output_folder, duration=0.75)


if __name__ == "__main__":
    main()