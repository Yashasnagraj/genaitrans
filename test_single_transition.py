"""
Quick test script for a single transition
"""

import cv2
import numpy as np
from transitions import whip_pan, flash, zoom_transition, spin

def test_single_transition():
    """Test a single transition with static images"""
    
    # Create test frames (colored rectangles)
    h, w = 480, 640
    frame1 = np.full((h, w, 3), (255, 100, 100), dtype=np.uint8)  # Blue-ish
    frame2 = np.full((h, w, 3), (100, 255, 100), dtype=np.uint8)  # Green-ish
    
    # Add some text to make it interesting
    cv2.putText(frame1, "Frame A", (w//2-50, h//2), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
    cv2.putText(frame2, "Frame B", (w//2-50, h//2), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)
    
    # Test different transitions
    transitions_to_test = [
        ("WhipPan", lambda p: whip_pan(frame1, frame2, p, 'left_to_right')),
        ("Flash", lambda p: flash(frame1, frame2, p)),
        ("Zoom", lambda p: zoom_transition(frame1, frame2, p, 'in')),
        ("Spin", lambda p: spin(frame1, frame2, p))
    ]
    
    print("Testing transitions with static frames...")
    print("="*50)
    
    for name, transition_func in transitions_to_test:
        print(f"\nTesting {name} transition:")
        
        # Create output folder
        import os
        output_dir = "test_transitions"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # Generate frames at different progress points
        progress_points = [0.0, 0.25, 0.5, 0.75, 1.0]
        
        for progress in progress_points:
            try:
                result = transition_func(progress)
                output_file = os.path.join(output_dir, f"{name.lower()}_{int(progress*100):03d}.jpg")
                cv2.imwrite(output_file, result)
                print(f"  Progress {progress:.2f}: Saved to {output_file}")
            except Exception as e:
                print(f"  Progress {progress:.2f}: Error - {e}")
        
        # Create a simple video from frames
        try:
            video_output = os.path.join(output_dir, f"{name.lower()}_test.mp4")
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(video_output, fourcc, 10.0, (w, h))
            
            # Generate 30 frames for a 3-second video at 10fps
            for i in range(30):
                progress = i / 29
                result = transition_func(progress)
                out.write(result)
            
            out.release()
            print(f"  Video saved to: {video_output}")
        except Exception as e:
            print(f"  Video creation failed: {e}")
    
    print("\n" + "="*50)
    print("Test complete! Check the 'test_transitions' folder for outputs.")

if __name__ == "__main__":
    test_single_transition()