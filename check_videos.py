"""
Diagnostic script to check video content and find black frames
"""

try:
    from moviepy import VideoFileClip
except ImportError:
    from moviepy.editor import VideoFileClip
import numpy as np

def check_video_for_black_frames(video_path, sample_points=10):
    """
    Check a video for black frames at various points
    """
    print(f"\nChecking: {video_path}")
    print("-" * 50)
    
    clip = VideoFileClip(video_path)
    duration = clip.duration
    
    print(f"Duration: {duration:.2f} seconds")
    print(f"Resolution: {clip.w}x{clip.h}")
    print(f"FPS: {clip.fps}")
    
    # Check frames at different time points
    print(f"\nChecking {sample_points} sample points:")
    
    for i in range(sample_points):
        t = (i / (sample_points - 1)) * (duration - 0.01)  # Sample across the video
        frame = clip.get_frame(t)
        
        # Calculate average brightness
        avg_brightness = np.mean(frame)
        is_black = avg_brightness < 0.01  # Threshold for "black"
        
        print(f"  Time {t:.2f}s: Avg brightness = {avg_brightness:.3f} {'[BLACK]' if is_black else '[OK]'}")
    
    # Check specifically the beginning and end
    print("\nDetailed check of critical points:")
    
    # First 5 frames
    print("First 5 frames:")
    for i in range(5):
        t = i / clip.fps
        if t < duration:
            frame = clip.get_frame(t)
            avg_brightness = np.mean(frame)
            print(f"  Frame {i} (t={t:.3f}s): brightness = {avg_brightness:.3f}")
    
    # Last 5 frames  
    print("Last 5 frames:")
    for i in range(5):
        t = duration - ((5-i) / clip.fps)
        if t > 0:
            frame = clip.get_frame(t)
            avg_brightness = np.mean(frame)
            print(f"  Frame -{5-i} (t={t:.3f}s): brightness = {avg_brightness:.3f}")
    
    clip.close()

def main():
    print("="*60)
    print("VIDEO DIAGNOSTIC CHECK")
    print("="*60)
    
    # Check source videos
    print("\n[SOURCE VIDEOS]")
    check_video_for_black_frames("edge1.mp4")
    check_video_for_black_frames("edge2.mp4")
    
    # Check output videos
    print("\n[OUTPUT VIDEOS]")
    output_videos = [
        "transition_outputs/zoom_fast_complete.mp4",
        "transition_outputs/flash_fast.mp4"
    ]
    
    for video_path in output_videos:
        try:
            check_video_for_black_frames(video_path)
        except Exception as e:
            print(f"Error checking {video_path}: {e}")
    
    print("\n" + "="*60)
    print("DIAGNOSTIC COMPLETE")
    print("="*60)

if __name__ == "__main__":
    main()