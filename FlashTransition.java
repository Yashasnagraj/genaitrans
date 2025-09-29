package com.example;

import java.awt.AlphaComposite;
import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.image.BufferedImage;

import org.bytedeco.ffmpeg.global.avcodec;
import org.bytedeco.ffmpeg.global.avutil;
import org.bytedeco.javacv.FFmpegFrameGrabber;
import org.bytedeco.javacv.FFmpegFrameRecorder;
import org.bytedeco.javacv.FFmpegLogCallback;
import org.bytedeco.javacv.Frame;
import org.bytedeco.javacv.Java2DFrameConverter;

public class FlashTransition {

    // --- CONFIGURATION ---
    private static final String INPUT_VIDEO_1 = "video3.mp4"; // Use your input video
    private static final String INPUT_VIDEO_2 = "video2.mp4"; // Use your input video
    private static final String OUTPUT_VIDEO = "output_flash_transition.mp4";

    // MODIFIED: Increased duration for a longer, softer flash.
    private static final double TRANSITION_DURATION = 0.75; 

    public static void main(String[] args) throws Exception {
        FFmpegLogCallback.set();

        FFmpegFrameGrabber grabber1 = new FFmpegFrameGrabber(INPUT_VIDEO_1);
        FFmpegFrameGrabber grabber2 = new FFmpegFrameGrabber(INPUT_VIDEO_2);

        // Get the total length of the first video and reset the grabber
        grabber1.start();
        int totalFramesInClip1 = grabber1.getLengthInFrames();
        grabber1.stop();
        grabber1.start();
        
        grabber2.start();

        // Robust audio setup
        int outputAudioChannels;
        int outputSampleRate;
        if (grabber1.getAudioChannels() > 0) {
            outputAudioChannels = grabber1.getAudioChannels();
            outputSampleRate = grabber1.getSampleRate();
        } else if (grabber2.getAudioChannels() > 0) {
            outputAudioChannels = grabber2.getAudioChannels();
            outputSampleRate = grabber2.getSampleRate();
        } else {
            outputAudioChannels = 0;
            outputSampleRate = 0;
        }

        FFmpegFrameRecorder recorder = new FFmpegFrameRecorder(
            OUTPUT_VIDEO,
            grabber1.getImageWidth(),
            grabber1.getImageHeight(),
            outputAudioChannels
        );
        double frameRate = grabber1.getFrameRate();
        recorder.setFrameRate(frameRate);
        recorder.setVideoCodec(avcodec.AV_CODEC_ID_H264);
        recorder.setPixelFormat(avutil.AV_PIX_FMT_YUV420P);
        recorder.setVideoOption("crf", "18");
        recorder.setVideoOption("preset", "fast");

        if (outputAudioChannels > 0) {
            recorder.setAudioCodec(avcodec.AV_CODEC_ID_AAC);
            recorder.setSampleRate(outputSampleRate);
        }

        recorder.start();

        Java2DFrameConverter converter = new Java2DFrameConverter();

        // --- Core Logic ---
        int totalTransitionFrames = (int) Math.round(TRANSITION_DURATION * frameRate);
        if (totalTransitionFrames % 2 != 0) totalTransitionFrames++;
        int halfTransitionFrames = totalTransitionFrames / 2;

        long framesToPlayCleanly = totalFramesInClip1 - halfTransitionFrames;

        if (framesToPlayCleanly < 0) {
            System.err.println("Error: Video 1 is shorter than the transition duration!");
            recorder.close(); grabber1.close(); grabber2.close();
            return;
        }

        // 1. Play Video 1 up until the transition starts
        System.out.println("Part 1: Playing initial clip up to the transition point...");
        for (int i = 0; i < framesToPlayCleanly; i++) {
            recorder.record(grabber1.grab());
        }

        // 2. Perform the two-part Flash Transition
        System.out.println("Part 2: Performing flash transition...");
        Frame lastGoodFrame = null;

        // Part 2a: Fade to white
        for (int i = 0; i < halfTransitionFrames; i++) {
            Frame sourceFrame = grabber1.grab();
            if (sourceFrame == null || sourceFrame.image == null) sourceFrame = lastGoodFrame;
            if (sourceFrame == null) continue;
            
            double progress = (double) i / (totalTransitionFrames - 1);
            processTransitionFrame(sourceFrame, progress, converter, recorder);

            if (sourceFrame.image != null) lastGoodFrame = sourceFrame.clone();
        }

        // Part 2b: Fade from white
        lastGoodFrame = null; // Reset for the new video
        for (int i = 0; i < halfTransitionFrames; i++) {
            Frame sourceFrame = grabber2.grab();
            if (sourceFrame == null || sourceFrame.image == null) sourceFrame = lastGoodFrame;
            if (sourceFrame == null) continue;
            
            double progress = (double) (i + halfTransitionFrames) / (totalTransitionFrames - 1);
            processTransitionFrame(sourceFrame, progress, converter, recorder);

            if (sourceFrame.image != null) lastGoodFrame = sourceFrame.clone();
        }

        // 3. Play the rest of Video 2
        System.out.println("Part 3: Playing final clip...");
        while ((lastGoodFrame = grabber2.grab()) != null) {
            recorder.record(lastGoodFrame);
        }

        System.out.println("Finalizing video...");
        recorder.close();
        grabber1.close();
        grabber2.close();
        System.out.println("Done! Video saved to " + OUTPUT_VIDEO);
    }

    /**
     * Processes a single frame for the transition by drawing a white overlay directly onto it.
     * @param sourceFrame The frame to process.
     * @param progress The progress (0-1) of the entire transition.
     */
    private static void processTransitionFrame(Frame sourceFrame, double progress, Java2DFrameConverter converter, FFmpegFrameRecorder recorder) throws Exception {
        // If the frame is audio-only, just record it and return.
        if (sourceFrame.image == null) {
            if (sourceFrame.samples != null && recorder.getAudioChannels() > 0) {
                recorder.record(sourceFrame);
            }
            return;
        }

        BufferedImage frameImage = converter.convert(sourceFrame);
        if (frameImage == null) return;

        // --- Calculate Flash Intensity ---
        // This creates a "triangle" or "tent" animation: 0 -> 1 -> 0
        float flashIntensity;
        if (progress < 0.5) {
            flashIntensity = (float) (progress / 0.5); // Ramps up from 0.0 to 1.0
        } else {
            flashIntensity = (float) ((1.0 - progress) / 0.5); // Ramps down from 1.0 to 0.0
        }

        // Only apply the effect if it's visible (more than 0%)
        if (flashIntensity > 0.0f) {
            Graphics2D g2d = frameImage.createGraphics();
            // Set the opacity (alpha) of the white flash
            g2d.setComposite(AlphaComposite.getInstance(AlphaComposite.SRC_OVER, flashIntensity));
            g2d.setColor(Color.WHITE);
            g2d.fillRect(0, 0, frameImage.getWidth(), frameImage.getHeight());
            g2d.dispose();
        }

        // Convert the modified image back to a frame
        Frame outputFrame = converter.convert(frameImage);
        
        // Crucially, pass the original audio samples to the new, modified video frame
        if (sourceFrame.samples != null) {
            outputFrame.samples = sourceFrame.samples;
        }

        // Record the final frame with video and audio
        recorder.record(outputFrame);
    }
}