import customtkinter as ctk
import cv2
import mediapipe as mp
import pyautogui
import threading
import speech_recognition as sr
import screen_brightness_control as sbc
from AppOpener import open as open_app, close as close_app
import math
import numpy as np
import time

# UI Setup
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class VirtualMouseApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("AeroClick - Virtual Mouse")
        self.geometry("400x250")
        self.resizable(False, False)

        self.is_active = False
        
        # Indicator Setup (For Volume/Brightness popup)
        self.indicator_text = ""
        self.indicator_timer = 0

        # UI Elements
        self.status_label = ctk.CTkLabel(self, text="Status: INACTIVE", font=("Arial", 20, "bold"), text_color="red")
        self.status_label.pack(pady=30)

        self.btn_activate = ctk.CTkButton(self, text="ACTIVATE", command=self.activate, fg_color="green", hover_color="darkgreen")
        self.btn_activate.pack(pady=10)

        self.btn_deactivate = ctk.CTkButton(self, text="DEACTIVATE", command=self.deactivate, fg_color="gray")
        self.btn_deactivate.pack(pady=10)

    def show_indicator(self, text):
        """Ye function screen par notification set karega"""
        self.indicator_text = text
        self.indicator_timer = time.time()
        print(f"System: {text}")

    def activate(self):
        if not self.is_active:
            self.is_active = True
            self.status_label.configure(text="Status: ACTIVE", text_color="#00FF00")
            self.btn_activate.configure(state="disabled", fg_color="gray")
            self.btn_deactivate.configure(state="normal", fg_color="red")
            
            # Start Background Threads
            threading.Thread(target=self.vision_task, daemon=True).start()
            threading.Thread(target=self.voice_task, daemon=True).start()

    def deactivate(self):
        if self.is_active:
            self.is_active = False
            self.status_label.configure(text="Status: INACTIVE", text_color="red")
            self.btn_activate.configure(state="normal", fg_color="green")
            self.btn_deactivate.configure(state="disabled", fg_color="gray")

    # --- VOICE CONTROL THREAD ---
    def voice_task(self):
        recognizer = sr.Recognizer()
        while self.is_active:
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                try:
                    audio = recognizer.listen(source, timeout=3, phrase_time_limit=4)
                    command = recognizer.recognize_google(audio).lower()
                    print(f"Heard: {command}")

                    if command.startswith("open "):
                        app_name = command.replace("open ", "").strip()
                        self.show_indicator(f"Opening {app_name.capitalize()}")
                        open_app(app_name, match_closest=True)
                        
                    elif command.startswith("close "):
                        app_name = command.replace("close ", "").strip()
                        self.show_indicator(f"Closing {app_name.capitalize()}")
                        close_app(app_name, match_closest=True)
                        
                    elif "next page" in command:
                        self.show_indicator("Next Page")
                        pyautogui.hotkey('alt', 'right')
                        
                    elif "back page" in command:
                        self.show_indicator("Back Page")
                        pyautogui.hotkey('alt', 'left')
                        
                    elif "increase volume" in command:
                        for _ in range(5): pyautogui.press('volumeup')
                        self.show_indicator("Volume Increased 10%")
                        
                    elif "decrease volume" in command:
                        for _ in range(5): pyautogui.press('volumedown')
                        self.show_indicator("Volume Decreased 10%")
                        
                    elif "increase brightness" in command:
                        current = sbc.get_brightness(display=0)[0]
                        new_val = min(100, current + 10)
                        sbc.set_brightness(new_val)
                        self.show_indicator(f"Brightness: {new_val}%")
                        
                    elif "decrease brightness" in command:
                        current = sbc.get_brightness(display=0)[0]
                        new_val = max(0, current - 10)
                        sbc.set_brightness(new_val)
                        self.show_indicator(f"Brightness: {new_val}%")
                        
                except:
                    pass

    # --- HAND GESTURE & CAMERA THREAD ---
    def vision_task(self):
        cap = cv2.VideoCapture(0)
        mp_hands = mp.solutions.hands
        mp_draw = mp.solutions.drawing_utils
        hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
        
        screen_w, screen_h = pyautogui.size()
        cam_w, cam_h = 640, 480
        cap.set(3, cam_w)
        cap.set(4, cam_h)

        plocX, plocY = 0, 0
        prev_y_scroll = 0

        while self.is_active and cap.isOpened():
            success, img = cap.read()
            if not success: continue

            img = cv2.flip(img, 1) 
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = hands.process(img_rgb)

            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
                    lm = hand_landmarks.landmark
                    
                    x_thumb, y_thumb = int(lm[4].x * cam_w), int(lm[4].y * cam_h)
                    x_index, y_index = int(lm[8].x * cam_w), int(lm[8].y * cam_h)
                    x_mid, y_mid = int(lm[12].x * cam_w), int(lm[12].y * cam_h)

                    cv2.circle(img, (x_thumb, y_thumb), 8, (255, 0, 255), cv2.FILLED)
                    cv2.circle(img, (x_index, y_index), 8, (255, 0, 255), cv2.FILLED)
                    cv2.circle(img, (x_mid, y_mid), 8, (255, 0, 255), cv2.FILLED)

                    index_up = lm[8].y < lm[6].y
                    mid_up = lm[12].y < lm[10].y

                    dist_thumb_index = math.hypot(x_index - x_thumb, y_index - y_thumb)
                    dist_index_mid = math.hypot(x_index - x_mid, y_index - y_mid)
                    dist_thumb_mid = math.hypot(x_mid - x_thumb, y_mid - y_thumb)

                    # 1. SCROLL MODE & RIGHT CLICK
                    if index_up and mid_up and dist_index_mid < 40:
                        if dist_thumb_index < 40 and dist_thumb_mid < 40:
                            self.show_indicator("RIGHT CLICK")
                            pyautogui.rightClick()
                            time.sleep(0.5)
                        elif dist_thumb_index > 50:
                            dy = y_index - prev_y_scroll
                            if dy > 15: 
                                self.show_indicator("SCROLL DOWN")
                                pyautogui.scroll(-250)
                            elif dy < -15: 
                                self.show_indicator("SCROLL UP")
                                pyautogui.scroll(250)
                            prev_y_scroll = y_index

                    # 2. MOVE & LEFT CLICK
                    elif index_up and not mid_up:
                        x3 = np.interp(x_index, (100, cam_w-100), (0, screen_w))
                        y3 = np.interp(y_index, (100, cam_h-100), (0, screen_h))
                        
                        clocX = plocX + (x3 - plocX) / 5
                        clocY = plocY + (y3 - plocY) / 5
                        try: pyautogui.moveTo(clocX, clocY)
                        except: pass
                        plocX, plocY = clocX, clocY

                        if dist_thumb_index < 30:
                            self.show_indicator("LEFT CLICK")
                            pyautogui.click()
                            time.sleep(0.3)

            # --- VISUAL FEEDBACK ON SCREEN ---
            # Agar koi command execute hui hai pichle 2 second mein, toh usko screen par dikhao
            if time.time() - self.indicator_timer < 2:
                # Text with background shadow for better visibility
                cv2.putText(img, self.indicator_text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 5)
                cv2.putText(img, self.indicator_text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

            cv2.imshow("Gesture & Command Viewer", img)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                pass
        
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    app = VirtualMouseApp()
    app.mainloop()