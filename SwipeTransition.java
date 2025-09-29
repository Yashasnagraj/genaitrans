package com.example;

import java.awt.Graphics2D;
import java.awt.Color;
import java.awt.image.BufferedImage;

import org.bytedeco.ffmpeg.global.avcodec;
import org.bytedeco.ffmpeg.global.avutil;
import org.bytedeco.javacv.FFmpegFrameGrabber;
import org.bytedeco.javacv.FFmpegFrameRecorder;
import org.bytedeco.javacv.FFmpegLogCallback;
import org.bytedeco.javacv.Frame;
import org.bytedeco.javacv.Java2DFrameConverter;

/**
 * This class creates a video with a "Swipe" (Push/Slide) transition effect
 * where the second video slides in and pushes the first video off-screen.
 * The direction of the swipe is configurable. This version includes
 * extremely robust frame handling to prevent any unexpected color artifacts
 * and has an adjustable transition speed.
 */
public class SwipeTransition {

    // --- CONFIGURATION ---
    // Make sure these video files exist in your project's root directory
    // (e.g., C:\Users\rakir\Downloads\transitionsssss-master (1)\transitionsssss-master\)
    private static final String INPUT_VIDEO_1 = "video2.mp4"; // Path to your first input video
    private static final String INPUT_VIDEO_2 = "video5.mp4"; // Path to your second input video
    private static final String OUTPUT_VIDEO = "output_swipe_transition.mp4"; // Name for the output video

    // Duration of the transition in seconds.
    // Reduced for a faster, more dynamic effect.
    private static final double TRANSITION_DURATION = 0.8; // 0.8 seconds for a faster swipe

    // Define the direction of the swipe
    private static final SwipeDirection SWIPE_DIRECTION = SwipeDirection.LEFT_TO_RIGHT; // Default: Left to Right

    // Enum to define possible swipe directions
    private enum SwipeDirection {
        LEFT_TO_RIGHT,
        RIGHT_TO_LEFT,
        TOP_TO_BOTTOM,
        BOTTOM_TO_TOP
    }

    public static void main(String[] args) throws Exception {
        // Set up FFmpeg logging to see detailed output in the console
        FFmpegLogCallback.set();

        // Initialize frame grabbers for both input videos
        FFmpegFrameGrabber grabber1 = new FFmpegFrameGrabber(INPUT_VIDEO_1);
        FFmpegFrameGrabber grabber2 = new FFmpegFrameGrabber(INPUT_VIDEO_2);

        // Start grabber1 to get its properties (like total frames, width, height, frame rate)
        grabber1.start();
        int totalFramesInClip1 = grabber1.getLengthInFrames();
        int videoWidth = grabber1.getImageWidth();
        int videoHeight = grabber1.getImageHeight();
        double frameRate = grabber1.getFrameRate();
        grabber1.stop(); // Stop and restart to ensure we start from the beginning of the video
        grabber1.start();

        // Start grabber2
        grabber2.start();

        // --- Audio Setup ---
        // Determine common audio properties from input videos.
        // If one video has audio and the other doesn't, use the properties of the one that does.
        int outputAudioChannels;
        int outputSampleRate;
        if (grabber1.getAudioChannels() > 0) {
            outputAudioChannels = grabber1.getAudioChannels();
            outputSampleRate = grabber1.getSampleRate();
        } else if (grabber2.getAudioChannels() > 0) {
            outputAudioChannels = grabber2.getAudioChannels();
            outputSampleRate = grabber2.getSampleRate();
        } else {
            // No audio in either source, so set channels to 0
            outputAudioChannels = 0;
            outputSampleRate = 0;
        }

        // Initialize the FFmpeg frame recorder for the output video
        FFmpegFrameRecorder recorder = new FFmpegFrameRecorder(
            OUTPUT_VIDEO,
            videoWidth,
            videoHeight,
            outputAudioChannels // Number of audio channels (0 if no audio)
        );

        // Configure video settings for the recorder
        recorder.setFrameRate(frameRate);
        recorder.setVideoCodec(avcodec.AV_CODEC_ID_H264); // H.264 video codec for good compression
        recorder.setPixelFormat(avutil.AV_PIX_FMT_YUV420P); // YUV 4:2:0 planar pixel format (common for H.264)
        recorder.setVideoOption("crf", "18"); // Constant Rate Factor: 0 (lossless) to 51 (worst quality). 18-24 is good.
        recorder.setVideoOption("preset", "fast"); // Encoding speed: ultrafast, superfast, fast, medium, slow, etc.

        // Configure audio settings if audio channels are present
        if (outputAudioChannels > 0) {
            recorder.setAudioCodec(avcodec.AV_CODEC_ID_AAC); // AAC audio codec
            recorder.setSampleRate(outputSampleRate);
            recorder.setAudioBitrate(128000); // 128 kbps audio bitrate
        }

        recorder.start(); // Start the recorder

        // Converter to transform JavaCV Frames to AWT BufferedImages and vice-versa
        Java2DFrameConverter converter = new Java2DFrameConverter();

        // --- Core Logic for Transition ---
        // Calculate the number of frames for the transition
        int totalTransitionFrames = (int) Math.round(TRANSITION_DURATION * frameRate);

        // Calculate the starting frame for the transition in the first video
        // We want the transition to start 'totalTransitionFrames' before the end of video1.
        long framesToPlayCleanly = totalFramesInClip1 - totalTransitionFrames;
        if (framesToPlayCleanly < 0) {
            System.err.println("Warning: Video 1 is shorter than the transition duration. Transition will start earlier.");
            framesToPlayCleanly = 0; // Start transition immediately if video1 is too short
        }

        // 1. Play Video 1 up until the transition starts
        System.out.println("Part 1: Playing initial clip up to the transition point...");
        for (int i = 0; i < framesToPlayCleanly; i++) {
            Frame frame = grabber1.grab();
            if (frame != null) {
                recorder.record(frame);
            }
        }

        // 2. Perform the Swipe (Push/Slide) Transition
        System.out.println("Part 2: Performing swipe (push/slide) transition...");
        Frame frame1;
        Frame frame2;
        Frame lastGoodFrame1 = null;
        Frame lastGoodFrame2 = null;

        for (int i = 0; i < totalTransitionFrames; i++) {
            // Grab frames from both videos for the transition
            frame1 = grabber1.grab();
            frame2 = grabber2.grab();

            // --- Robust Frame Handling for image data ---
            // If current frame1 is null or has no image, try to use the last good frame1.
            // If last good frame1 is also null, create a blank black frame.
            if (frame1 == null || frame1.image == null) {
                if (lastGoodFrame1 != null) {
                    frame1 = lastGoodFrame1;
                } else {
                    // Create a blank black frame if no valid frame1 is available
                    frame1 = converter.convert(createBlankBlackImage(videoWidth, videoHeight));
                }
            }
            // Same logic for frame2
            if (frame2 == null || frame2.image == null) {
                if (lastGoodFrame2 != null) {
                    frame2 = lastGoodFrame2;
                } else {
                    // Create a blank black frame if no valid frame2 is available
                    frame2 = converter.convert(createBlankBlackImage(videoWidth, videoHeight));
                }
            }
            
            // If after all attempts, both frames are still effectively null (no image data),
            // it means both videos have ended or are severely corrupted. Break.
            if ((frame1 == null || frame1.image == null) && (frame2 == null || frame2.image == null)) {
                System.err.println("Warning: Both video streams ended prematurely during transition and no valid frames could be generated.");
                break;
            }
            
            // Calculate transition progress (0.0 to 1.0)
            double progress = (double) i / (totalTransitionFrames - 1);
            
            // Process and record the transition frame
            processSwipeFrame(frame1, frame2, progress, converter, recorder, videoWidth, videoHeight, SWIPE_DIRECTION);

            // Update last good frames for the next iteration
            if (frame1 != null && frame1.image != null) lastGoodFrame1 = frame1.clone();
            if (frame2 != null && frame2.image != null) lastGoodFrame2 = frame2.clone();
        }

        // 3. Play the rest of Video 2
        System.out.println("Part 3: Playing final clip...");
        Frame lastGoodFrame = null;
        while ((lastGoodFrame = grabber2.grab()) != null) {
            recorder.record(lastGoodFrame);
        }

        System.out.println("Finalizing video...");
        recorder.close(); // Close the recorder
        grabber1.close(); // Close grabber1
        grabber2.close(); // Close grabber2
        System.out.println("Done! Video saved to " + OUTPUT_VIDEO);
    }

    /**
     * Processes a single frame for the swipe (push/slide) transition.
     * It draws the second video's frame sliding in to push the first video's frame off-screen.
     *
     * @param frame1 The current frame from the first video.
     * @param frame2 The current frame from the second video.
     * @param progress The progress (0-1) of the transition.
     * @param converter The Java2DFrameConverter for image conversion.
     * @param recorder The FFmpegFrameRecorder to record the combined frame.
     * @param width The width of the video.
     * @param height The height of the video.
     * @param direction The direction of the swipe.
     * @throws Exception If an error occurs during frame processing or recording.
     */
    private static void processSwipeFrame(Frame frame1, Frame frame2, double progress,
                                      Java2DFrameConverter converter, FFmpegFrameRecorder recorder,
                                      int width, int height, SwipeDirection direction) throws Exception {

    // Convert image frames to BufferedImages
    BufferedImage image1 = converter.convert(frame1);
    BufferedImage image2 = converter.convert(frame2);

    // Create a clean combined image
    BufferedImage combinedImage = new BufferedImage(width, height, BufferedImage.TYPE_INT_RGB);
    Graphics2D g2d = combinedImage.createGraphics();
    g2d.setColor(Color.BLACK);
    g2d.fillRect(0, 0, width, height);

    int x1 = 0, y1 = 0, x2 = 0, y2 = 0;

    switch (direction) {
        case LEFT_TO_RIGHT:
            x1 = (int) (-width * progress);
            x2 = (int) (width * (1 - progress));
            break;
        case RIGHT_TO_LEFT:
            x1 = (int) (width * progress);
            x2 = (int) (-width * (1 - progress));
            break;
        case TOP_TO_BOTTOM:
            y1 = (int) (-height * progress);
            y2 = (int) (height * (1 - progress));
            break;
        case BOTTOM_TO_TOP:
            y1 = (int) (height * progress);
            y2 = (int) (-height * (1 - progress));
            break;
    }

    // Draw both images
    if (image1 != null) g2d.drawImage(image1, x1, y1, width, height, null);
    if (image2 != null) g2d.drawImage(image2, x2, y2, width, height, null);
    g2d.dispose();

    // Convert to Frame (without audio samples)
    Frame outputFrame = converter.convert(combinedImage);

    // DO NOT ATTACH AUDIO DURING TRANSITION
    // outputFrame.samples = null; // This line is now unnecessary

    // Record video frame only (no audio)
    recorder.record(outputFrame);
}


    /**
     * Helper method to create a blank black BufferedImage.
     * This is used as a fallback when a video frame cannot be grabbed.
     * @param width Width of the image.
     * @param height Height of the image.
     * @return A new BufferedImage filled with black.
     */
    private static BufferedImage createBlankBlackImage(int width, int height) {
        BufferedImage blankImage = new BufferedImage(width, height, BufferedImage.TYPE_INT_RGB);
        Graphics2D g2d = blankImage.createGraphics();
        g2d.setColor(Color.BLACK); // Explicitly fill with black
        g2d.fillRect(0, 0, width, height);
        g2d.dispose();
        return blankImage;
    }
}
