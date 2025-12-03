import speech_recognition as sr
import threading
import time
import os

# Suppress ALSA warnings
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"

# Redirect ALSA errors to /dev/null
from ctypes import *
ERROR_HANDLER_FUNC = CFUNCTYPE(None, c_char_p, c_int, c_char_p, c_int, c_char_p)
def py_error_handler(filename, line, function, err, fmt):
    pass
c_error_handler = ERROR_HANDLER_FUNC(py_error_handler)
try:
    asound = cdll.LoadLibrary('libasound.so.2')
    asound.snd_lib_error_set_handler(c_error_handler)
except:
    pass

class VoiceCommandHandler:
    def __init__(self):
        """Initialize voice command handler"""
        self.recognizer = sr.Recognizer()
        self.microphone = None
        self.is_listening = False
        self.callback = None
        self.listen_thread = None
        self.last_command = ""
        self.last_command_time = 0
        
        # Command mappings
        self.commands = {
            "capture": ["capture", "take photo", "take picture", "snapshot", "cheese"],
            "train": ["train", "train model", "learn faces", "start training"],
            "status": ["status", "who is there", "detect", "recognition status"],
            "stop": ["stop", "stop listening", "pause"],
            "start": ["start", "start listening", "resume", "listen"]
        }
        
        self._init_microphone()
    
    def _init_microphone(self):
        """Initialize microphone"""
        try:
            # List available microphones
            mic_list = sr.Microphone.list_microphone_names()
            print(f"[INFO] Available microphones: {mic_list}")
            
            if not mic_list:
                print("[WARNING] No microphones found")
                self.microphone = None
                return
            
            # Try to use the first available microphone
            self.microphone = sr.Microphone()
            
            # Adjust for ambient noise
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
            print("[INFO] Microphone initialized successfully")
            
        except OSError as e:
            print(f"[WARNING] Could not initialize microphone (OSError): {e}")
            self.microphone = None
        except Exception as e:
            print(f"[WARNING] Could not initialize microphone: {e}")
            self.microphone = None
    
    def is_available(self):
        """Check if voice control is available"""
        return self.microphone is not None
    
    def set_callback(self, callback):
        """Set callback function for when commands are recognized"""
        self.callback = callback
    
    def _match_command(self, text):
        """Match spoken text to a command"""
        text = text.lower().strip()
        
        for command, phrases in self.commands.items():
            for phrase in phrases:
                if phrase in text:
                    return command
        return None
    
    def _listen_loop(self):
        """Background listening loop"""
        while self.is_listening:
            try:
                with self.microphone as source:
                    print("[VOICE] Listening...")
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=3)
                
                try:
                    text = self.recognizer.recognize_google(audio)
                    print(f"[VOICE] Heard: {text}")
                    
                    command = self._match_command(text)
                    
                    if command:
                        self.last_command = command
                        self.last_command_time = time.time()
                        print(f"[VOICE] Command recognized: {command}")
                        
                        if self.callback:
                            self.callback(command, text)
                    
                except sr.UnknownValueError:
                    pass  # Speech was unintelligible
                except sr.RequestError as e:
                    print(f"[VOICE] Could not request results: {e}")
                    
            except sr.WaitTimeoutError:
                pass  # No speech detected
            except Exception as e:
                print(f"[VOICE] Error in listen loop: {e}")
                time.sleep(1)
    
    def start_listening(self):
        """Start listening for voice commands"""
        if not self.is_available():
            return False, "Microphone not available"
        
        if self.is_listening:
            return True, "Already listening"
        
        self.is_listening = True
        self.listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.listen_thread.start()
        
        return True, "Voice control started"
    
    def stop_listening(self):
        """Stop listening for voice commands"""
        self.is_listening = False
        return True, "Voice control stopped"
    
    def get_status(self):
        """Get voice control status"""
        return {
            "available": self.is_available(),
            "listening": self.is_listening,
            "last_command": self.last_command,
            "last_command_time": self.last_command_time
        }
    
    def listen_once(self):
        """Listen for a single command (blocking)"""
        if not self.is_available():
            return None, "Microphone not available"
        
        try:
            with self.microphone as source:
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=3)
            
            text = self.recognizer.recognize_google(audio)
            command = self._match_command(text)
            
            return command, text
            
        except sr.WaitTimeoutError:
            return None, "No speech detected"
        except sr.UnknownValueError:
            return None, "Could not understand speech"
        except sr.RequestError as e:
            return None, f"Speech service error: {e}"