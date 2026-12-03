"""Webcam se frame lena."""
import cv2


class Camera:
    def __init__(self, index=0):
        self.cap = cv2.VideoCapture(index)
        if not self.cap.isOpened():
            self.cap.release()
            raise RuntimeError("Camera nahi khula")

    def read(self):
        """Mirror kiya hua frame deta hai, na mile to None."""
        ok, frame = self.cap.read()
        return cv2.flip(frame, 1) if ok else None

    def release(self):
        self.cap.release()
