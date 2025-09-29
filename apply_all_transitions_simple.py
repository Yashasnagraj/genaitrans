"""
Simple script to apply all transitions between two videos
Saves each transition as a separate MP4 file
"""

import cv2
import numpy as np
import os
from transitions import (
    whip_pan, flash, swipe, zoom_transition,
    edge_glitch, spin, directional_blur_transition
)

def read_video_frames(video_path, max_frames=None):
    """Read frames from a video file"""
    cap = cv2.VideoCapture(video_path)
    frames = []
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(frame)
        if max_frames and len(frames) >= max_frames:
            break
    
    cap.release()
    return frames, fps

def write_video(frames, output_path, fps=30):
    """Write frames to an MP4 video file"""
    if not frames:
        return False
    
    h, w = frames[0].shape[:2]
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (w, h))
    
    for frame in frames:
        out.write(frame)
    
    out.release()
    return True

def apply_transition(frame_a, frame_b, transition_func, duration_frames=30):
    """Apply a transition between two frames over duration_frames"""
    transition_frames = []
    
    for i in range(duration_frames):
        progress = i / (duration_frames - 1)
        try:
            result = transition_func(frame_a, frame_b, progress)
            transition_frames.append(result)
        except Exception as e:
            print(f"    Frame {i}: Error - {e}")
            # Use simple blend as fallback
            alpha = progress
            result = cv2.addWeighted(frame_a, 1-alpha, frame_b, alpha, 0)
            transition_frames.append(result)
    
    return transition_frames

def main():
    # Input videos
    video1_path = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge1.mp4"
    video2_path = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
    output_folder = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\transition_outputs"
    
    # Create output folder
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    print("Loading videos...")
    frames1, fps1 = read_video_frames(video1_path, max_frames=150)
    frames2, fps2 = read_video_frames(video2_path, max_frames=150)
    
    if not frames1 or not frames2:
        print("Error: Could not read video frames")
        return
    
    print(f"Video 1: {len(frames1)} frames at {fps1:.2f} fps")
    print(f"Video 2: {len(frames2)} frames at {fps2:.2f} fps")
    
    # Use last frame of video1 and first frame of video2
    frame_a = frames1[-1]
    frame_b = frames2[0]
    
    # Ensure frames have same size
    h1, w1 = frame_a.shape[:2]
    h2, w2 = frame_b.shape[:2]
    if (h1, w1) != (h2, w2):
        print(f"Resizing frames to match: {w1}x{h1}")
        frame_b = cv2.resize(frame_b, (w1, h1))
    
    # Define all transitions
    transitions = [
        # Whip Pan variations
        ("whippan_lr", lambda a, b, p: whip_pan(a, b, p, 'left_to_right')),
        ("whippan_rl", lambda a, b, p: whip_pan(a, b, p, 'right_to_left')),
        ("whippan_tb", lambda a, b, p: whip_pan(a, b, p, 'top_to_bottom')),
        ("whippan_bt", lambda a, b, p: whip_pan(a, b, p, 'bottom_to_top')),
        
        # Flash variations
        ("flash_standard", lambda a, b, p: flash(a, b, p)),
        ("flash_triangular", lambda a, b, p: flash(a, b, p, fade_curve='triangular')),
        ("flash_smooth", lambda a, b, p: flash(a, b, p, fade_curve='smooth')),
        ("flash_sharp", lambda a, b, p: flash(a, b, p, fade_curve='sharp')),
        
        # Swipe variations
        ("swipe_lr", lambda a, b, p: swipe(a, b, p, 'left_to_right')),
        ("swipe_rl", lambda a, b, p: swipe(a, b, p, 'right_to_left')),
        ("swipe_tb", lambda a, b, p: swipe(a, b, p, 'top_to_bottom')),
        ("swipe_bt", lambda a, b, p: swipe(a, b, p, 'bottom_to_top')),
        
        # Zoom variations
        ("zoom_in", lambda a, b, p: zoom_transition(a, b, p, 'in')),
        ("zoom_out", lambda a, b, p: zoom_transition(a, b, p, 'out')),
        
        # Edge Glitch
        ("edge_glitch", lambda a, b, p: edge_glitch(a, b, p)),
        
        # Spin
        ("spin_360", lambda a, b, p: spin(a, b, p, spin_degrees=360)),
        ("spin_720", lambda a, b, p: spin(a, b, p, spin_degrees=720)),
        
        # Blur variations
        ("blur_horizontal", lambda a, b, p: directional_blur_transition(a, b, p, angle=0)),
        ("blur_vertical", lambda a, b, p: directional_blur_transition(a, b, p, angle=90)),
        ("blur_diagonal", lambda a, b, p: directional_blur_transition(a, b, p, angle=45)),
    ]
    
    print(f"\nApplying {len(transitions)} transitions...")
    print("="*60)
    
    # Calculate transition duration (0.75 seconds)
    transition_duration_frames = int(fps1 * 0.75)
    
    successful = []
    failed = []
    
    for i, (name, transition_func) in enumerate(transitions, 1):
        print(f"\n[{i}/{len(transitions)}] Processing: {name}")
        output_path = os.path.join(output_folder, f"{name}_transition.mp4")
        
        try:
            # Apply transition
            transition_frames = apply_transition(
                frame_a, frame_b, transition_func, 
                transition_duration_frames
            )
            
            # Create full video: some frames from video1 + transition + some frames from video2
            full_video = []
            
            # Add last 30 frames from video1 (1 second at 30fps)
            start_frame = max(0, len(frames1) - 30)
            full_video.extend(frames1[start_frame:-1])
            
            # Add transition
            full_video.extend(transition_frames)
            
            # Add first 30 frames from video2
            full_video.extend(frames2[:30])
            
            # Write video
            success = write_video(full_video, output_path, fps1)
            
            if success:
                successful.append(name)
                print(f"  [SUCCESS] Saved to: {output_path}")
            else:
                failed.append((name, "Failed to write video"))
                print(f"  [FAILED] Could not write video")
                
        except Exception as e:
            failed.append((name, str(e)))
            print(f"  [FAILED] Error: {e}")
    
    # Print summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Total transitions: {len(transitions)}")
    print(f"Successful: {len(successful)}")
    print(f"Failed: {len(failed)}")
    
    if successful:
        print(f"\nSuccessful transitions:")
        for name in successful:
            print(f"  [OK] {name}_transition.mp4")
    
    if failed:
        print(f"\nFailed transitions:")
        for name, error in failed:
            print(f"  [ERROR] {name}: {error}")
    
    print(f"\nAll MP4 files saved to: {output_folder}")
    
    # Create summary file
    summary_path = os.path.join(output_folder, "transitions_summary.txt")
    with open(summary_path, 'w') as f:
        f.write("Video Transitions Summary\n")
        f.write("="*60 + "\n\n")
        f.write(f"Input Videos:\n")
        f.write(f"  1. {video1_path}\n")
        f.write(f"  2. {video2_path}\n\n")
        f.write(f"Results:\n")
        f.write(f"  Total: {len(transitions)}\n")
        f.write(f"  Successful: {len(successful)}\n")
        f.write(f"  Failed: {len(failed)}\n\n")
        
        if successful:
            f.write("Successful MP4 Files:\n")
            for name in successful:
                f.write(f"  {name}_transition.mp4\n")
    
    print(f"Summary saved to: {summary_path}")

if __name__ == "__main__":
    main()