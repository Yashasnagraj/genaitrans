package com.example;
import java.awt.AlphaComposite;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.geom.AffineTransform;
import java.awt.image.BufferedImage;

import org.bytedeco.ffmpeg.global.avcodec;
import org.bytedeco.ffmpeg.global.avutil;
import org.bytedeco.javacv.FFmpegFrameGrabber;
import org.bytedeco.javacv.FFmpegFrameRecorder;
import org.bytedeco.javacv.FFmpegLogCallback;
import org.bytedeco.javacv.Frame;
import org.bytedeco.javacv.Java2DFrameConverter;

public class SpinTransition {

    // --- CONFIGURATION ---
    private static final String INPUT_VIDEO_1 = "video3.mp4";
    private static final String INPUT_VIDEO_2 = "video2.mp4";
    private static final String OUTPUT_VIDEO = "output_spin_transition.mp4";

    // REMOVED: This constant is no longer needed.
    // private static final int PLAY_DURATION_BEFORE = 2; // seconds
    
    private static final double TRANSITION_DURATION = 0.5; // seconds
    private static final int SPIN_DEGREES = 360;
    private static final int BLUR_SAMPLES = 12;
    private static final float ROTATIONAL_BLUR_STRENGTH = 6.0f;
    private static final float RADIAL_BLUR_INTENSITY = 1.05f;


    public static void main(String[] args) throws Exception {
        FFmpegLogCallback.set();

        FFmpegFrameGrabber grabber1 = new FFmpegFrameGrabber(INPUT_VIDEO_1);
        FFmpegFrameGrabber grabber2 = new FFmpegFrameGrabber(INPUT_VIDEO_2);
        
        // --- NEW: Get video length and reset the grabber ---
        grabber1.start();
        int totalFramesInClip1 = grabber1.getLengthInFrames();
        // Reset the grabber by stopping and starting it again.
        grabber1.stop();
        grabber1.start();
        // --- END OF NEW LOGIC ---

        grabber2.start();

        int outputAudioChannels;
        int outputSampleRate;
        if (grabber1.getAudioChannels() > 0) {
            outputAudioChannels = grabber1.getAudioChannels();
            outputSampleRate = grabber1.getSampleRate();
        } else if (grabber2.getAudioChannels() > 0) {
            System.out.println("[WARN] Video 1 has no audio. Using audio settings from Video 2.");
            outputAudioChannels = grabber2.getAudioChannels();
            outputSampleRate = grabber2.getSampleRate();
        } else {
            System.out.println("[WARN] Neither input video has an audio track. Output will be silent.");
            outputAudioChannels = 0;
            outputSampleRate = 0;
        }

        FFmpegFrameRecorder recorder = new FFmpegFrameRecorder(
            OUTPUT_VIDEO,
            grabber1.getImageWidth(),
            grabber1.getImageHeight(),
            outputAudioChannels
        );

        recorder.setFrameRate(grabber1.getFrameRate());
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
        
        // --- NEW: Dynamic calculation of frames to play ---
        int transitionFrames = (int) (TRANSITION_DURATION * recorder.getFrameRate());
        int switchFrame = transitionFrames / 2; // This is half the transition duration in frames

        long framesToPlayCleanly = totalFramesInClip1 - switchFrame;

        if (framesToPlayCleanly < 0) {
            System.err.println("Error: Video 1 is shorter than the transition duration!");
            recorder.close(); grabber1.close(); grabber2.close();
            return;
        }

        // 1. Play the first part of Video 1
        System.out.println("Part 1: Playing initial clip up to the transition point...");
        for (int i = 0; i < framesToPlayCleanly; i++) {
            Frame frame = grabber1.grab();
            if (frame == null) break;
            recorder.record(frame);
        }

        // 2. Perform the Spin Transition
        System.out.println("Part 2: Performing fast spin transition with dramatic easing...");
        Frame lastFrameOfPart1 = null;

        for (int i = 0; i < transitionFrames; i++) {
            boolean isFirstHalf = i < switchFrame;
            Frame sourceFrame = isFirstHalf ? grabber1.grab() : grabber2.grab();

            if (sourceFrame == null) {
                 if (isFirstHalf && lastFrameOfPart1 != null) {
                    sourceFrame = lastFrameOfPart1;
                 } else {
                    continue;
                 }
            }

            if (isFirstHalf && sourceFrame.image != null) {
                lastFrameOfPart1 = sourceFrame.clone();
            }

            processAndRecordFrame(sourceFrame, i, transitionFrames, converter, recorder);
        }

        // 3. Play the rest of Video 2
        System.out.println("Part 3: Playing final clip...");
        Frame remainingFrame;
        while ((remainingFrame = grabber2.grab()) != null) {
            recorder.record(remainingFrame);
        }

        System.out.println("Finalizing video...");
        recorder.close();
        grabber1.close();
        grabber2.close();
        System.out.println("Done! Video saved to " + OUTPUT_VIDEO);
    }
    
    // ... (The rest of the methods are unchanged and correct) ...
    private static BufferedImage createPaddedImage(BufferedImage source) {
        int width = source.getWidth();
        int height = source.getHeight();
        int paddedWidth = width * 3;
        int paddedHeight = height * 3;

        BufferedImage paddedImage = new BufferedImage(paddedWidth, paddedHeight, source.getType());
        Graphics2D g2d = paddedImage.createGraphics();

        for (int y = 0; y < 3; y++) {
            for (int x = 0; x < 3; x++) {
                int dx1 = x * width, dy1 = y * height, dx2 = dx1 + width, dy2 = dy1 + height;
                int sx1 = (x % 2 == 0) ? 0 : width, sx2 = (x % 2 == 0) ? width : 0;
                int sy1 = (y % 2 == 0) ? 0 : height, sy2 = (y % 2 == 0) ? height : 0;
                if (x == 1) { sx1 = 0; sx2 = width; }
                if (y == 1) { sy1 = 0; sy2 = height; }
                g2d.drawImage(source, dx1, dy1, dx2, dy2, sx1, sy1, sx2, sy2, null);
            }
        }
        g2d.dispose();
        return paddedImage;
    }

    private static double easeQuinticInOut(double t) {
        return t < 0.5 ? 16 * t * t * t * t * t : 1 - Math.pow(-2 * t + 2, 5) / 2;
    }

    private static void processAndRecordFrame(Frame sourceFrame, int frameIndex, int totalTransitionFrames, Java2DFrameConverter converter, FFmpegFrameRecorder recorder) throws Exception {
        if (sourceFrame.image == null) {
            if (sourceFrame.samples != null && recorder.getAudioChannels() > 0) {
                 recorder.recordSamples(sourceFrame.samples);
            }
            return;
        }

        BufferedImage sourceImage = converter.convert(sourceFrame);
        if (sourceImage == null) return;

        BufferedImage paddedImage = createPaddedImage(sourceImage);

        double progress = (double) frameIndex / (totalTransitionFrames - 1);
        double easedProgress = easeQuinticInOut(progress);
        double currentBaseAngle = SPIN_DEGREES * easedProgress;

        int viewWidth = sourceImage.getWidth(), viewHeight = sourceImage.getHeight();
        int paddedWidth = paddedImage.getWidth(), paddedHeight = paddedImage.getHeight();

        BufferedImage finalImage = new BufferedImage(viewWidth, viewHeight, sourceImage.getType());
        Graphics2D g2d = finalImage.createGraphics();
        g2d.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR);

        float alpha = 1.0f / BLUR_SAMPLES;
        g2d.setComposite(AlphaComposite.getInstance(AlphaComposite.SRC_OVER, alpha));

        double effectProgress = Math.sin(progress * Math.PI);
        float rotationalBlurSpread = (float)(ROTATIONAL_BLUR_STRENGTH * effectProgress);
        float radialBlurSpread = (float)((RADIAL_BLUR_INTENSITY - 1.0f) * effectProgress);

        for (int i = 0; i < BLUR_SAMPLES; i++) {
            float sampleProgress = (i / (float)(BLUR_SAMPLES - 1)) - 0.5f;

            double sampleAngle = currentBaseAngle + (sampleProgress * rotationalBlurSpread);
            double sampleScale = 1.0 + (sampleProgress * radialBlurSpread);

            AffineTransform transform = new AffineTransform();
            transform.translate(viewWidth / 2.0, viewHeight / 2.0);
            transform.scale(sampleScale, sampleScale);
            transform.rotate(Math.toRadians(sampleAngle));
            transform.translate(-paddedWidth / 2.0, -paddedHeight / 2.0);

            g2d.setTransform(transform);
            g2d.drawImage(paddedImage, 0, 0, null);
        }
        g2d.dispose();

        Frame outputFrame = converter.convert(finalImage);
        if (sourceFrame.samples != null) {
            outputFrame.samples = sourceFrame.samples;
        }
        recorder.record(outputFrame);
    }
}