import pygame
import math
import struct
import random

class SoundEngine:
    def __init__(self, config):
        self.config = config
        self.sample_rate = 22050
        self.sounds = {}
        self.initialized = False
        
        # Active bgm state
        self.current_bgm_tempo = "normal"  # "normal", "fast", "slow"
        self.bgm_channel = None
        
        self.init_mixer()

    def init_mixer(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self.sample_rate, size=-16, channels=1)
            self.initialized = True
            
            # Generate all sounds
            self.generate_sfx_library()
        except Exception as e:
            print(f"Failed to initialize audio: {e}")
            self.initialized = False

    def play_sound(self, name):
        if not self.initialized or not self.config.sound_enabled:
            return
        sound = self.sounds.get(name)
        if sound:
            sound.set_volume(self.config.sfx_volume)
            sound.play()

    def play_bgm(self, tempo="normal"):
        if not self.initialized or not self.config.sound_enabled:
            return
            
        # If already playing this tempo, do nothing
        if self.bgm_channel and self.bgm_channel.get_busy() and self.current_bgm_tempo == tempo:
            return
            
        self.stop_bgm()
        
        self.current_bgm_tempo = tempo
        sound_name = f"bgm_{tempo}"
        sound = self.sounds.get(sound_name)
        
        if sound:
            sound.set_volume(self.config.bgm_volume)
            # Play in a loop (-1)
            self.bgm_channel = sound.play(loops=-1)

    def stop_bgm(self):
        if self.bgm_channel:
            self.bgm_channel.stop()
            self.bgm_channel = None

    def set_bgm_volume(self, val):
        self.config.bgm_volume = val
        if self.bgm_channel:
            self.bgm_channel.set_volume(val)

    def set_sfx_volume(self, val):
        self.config.sfx_volume = val

    def generate_sfx_library(self):
        # Generate SFX
        self.sounds["eat"] = self.generate_sweep(600, 1200, 0.08, "sine")
        self.sounds["turn"] = self.generate_tone(150, 0.02, "square")
        self.sounds["powerup"] = self.generate_arpeggio([400, 600, 800, 1200], 0.24, "sine")
        self.sounds["rotten"] = self.generate_sweep(350, 100, 0.25, "sawtooth")
        self.sounds["crash"] = self.generate_crash()
        self.sounds["hover"] = self.generate_tone(300, 0.04, "sine")
        self.sounds["click"] = self.generate_sweep(300, 500, 0.06, "sine")
        
        # Generate BGM loops for different tempos
        self.sounds["bgm_normal"] = self.generate_music_loop(tempo_scale=1.0)
        self.sounds["bgm_slow"] = self.generate_music_loop(tempo_scale=0.8)
        self.sounds["bgm_fast"] = self.generate_music_loop(tempo_scale=1.3)

    def generate_tone(self, freq, duration, wave_type="sine", volume=0.5):
        num_samples = int(self.sample_rate * duration)
        buffer = bytearray()
        
        for i in range(num_samples):
            t = float(i) / self.sample_rate
            
            if wave_type == "sine":
                val_f = math.sin(2.0 * math.pi * freq * t)
            elif wave_type == "square":
                val_f = 1.0 if math.sin(2.0 * math.pi * freq * t) >= 0 else -1.0
            elif wave_type == "triangle":
                val_f = 2.0 * abs(2.0 * ((freq * t) % 1.0) - 1.0) - 1.0
            else:  # sawtooth
                val_f = 2.0 * ((freq * t) % 1.0) - 1.0
                
            val = int(volume * 32767.0 * val_f)
            buffer.extend(struct.pack('<h', val))
            
        return pygame.mixer.Sound(buffer=buffer)

    def generate_sweep(self, start_freq, end_freq, duration, wave_type="sine", volume=0.5):
        num_samples = int(self.sample_rate * duration)
        buffer = bytearray()
        
        for i in range(num_samples):
            t = float(i) / self.sample_rate
            # Linear frequency sweep
            freq = start_freq + (end_freq - start_freq) * (t / duration)
            
            if wave_type == "sine":
                val_f = math.sin(2.0 * math.pi * freq * t)
            elif wave_type == "square":
                val_f = 1.0 if math.sin(2.0 * math.pi * freq * t) >= 0 else -1.0
            elif wave_type == "triangle":
                val_f = 2.0 * abs(2.0 * ((freq * t) % 1.0) - 1.0) - 1.0
            else:  # sawtooth
                val_f = 2.0 * ((freq * t) % 1.0) - 1.0
                
            # Envelope (decay volume at the end)
            env = 1.0 - (t / duration)
            val = int(volume * 32767.0 * val_f * env)
            buffer.extend(struct.pack('<h', val))
            
        return pygame.mixer.Sound(buffer=buffer)

    def generate_arpeggio(self, freqs, duration, wave_type="sine", volume=0.5):
        num_samples = int(self.sample_rate * duration)
        buffer = bytearray()
        step_duration = duration / len(freqs)
        
        for i in range(num_samples):
            t = float(i) / self.sample_rate
            step_idx = min(int(t / step_duration), len(freqs) - 1)
            freq = freqs[step_idx]
            
            val_f = math.sin(2.0 * math.pi * freq * t)
            # Add simple triangular harmonics
            val_f += 0.3 * (2.0 * abs(2.0 * ((freq * 2.0 * t) % 1.0) - 1.0) - 1.0)
            
            # Decay envelope for each note step
            step_t = t - (step_idx * step_duration)
            env = math.exp(-step_t * 15.0)
            
            val = int(volume * 32767.0 * val_f * env)
            buffer.extend(struct.pack('<h', val))
            
        return pygame.mixer.Sound(buffer=buffer)

    def generate_crash(self):
        duration = 0.5
        num_samples = int(self.sample_rate * duration)
        buffer = bytearray()
        
        for i in range(num_samples):
            t = float(i) / self.sample_rate
            
            # Sub-bass sweep
            freq = 180.0 * math.exp(-t * 8.0)
            sub = math.sin(2.0 * math.pi * freq * t)
            
            # White noise
            noise = random.uniform(-1.0, 1.0)
            
            # Mix noise and sub-bass
            env = math.exp(-t * 6.0)
            val_f = (0.5 * sub + 0.5 * noise) * env
            
            val = int(0.5 * 32767.0 * val_f)
            buffer.extend(struct.pack('<h', val))
            
        return pygame.mixer.Sound(buffer=buffer)

    def generate_music_loop(self, tempo_scale=1.0):
        # Generates a cool 4-bar lo-fi groove
        bpm = 120.0 * tempo_scale
        beat_duration = 60.0 / bpm
        total_beats = 8
        total_duration = beat_duration * total_beats
        num_samples = int(self.sample_rate * total_duration)
        
        buffer = bytearray()
        
        for i in range(num_samples):
            t = float(i) / self.sample_rate
            current_beat = t / beat_duration
            
            sample_value = 0.0
            
            # --- 1. Bassline ---
            # i - VI - VII - v progression: Am, F, G, Em
            # Notes: A (55Hz), F (43.7Hz), G (49Hz), E (41.2Hz)
            bass_notes = [55.0, 55.0, 43.65, 43.65, 49.0, 49.0, 41.2, 41.2]
            beat_idx = int(current_beat) % total_beats
            freq_bass = bass_notes[beat_idx]
            
            # Pluck envelope per beat
            beat_fraction = current_beat - int(current_beat)
            bass_env = math.exp(-beat_fraction * 3.5)
            # Bass wave (sine with a tiny bit of sawtooth grit)
            bass_wave = 0.8 * math.sin(2.0 * math.pi * freq_bass * t) + 0.2 * (2.0 * ((freq_bass * t) % 1.0) - 1.0)
            sample_value += 0.3 * bass_wave * bass_env
            
            # --- 2. Melody ---
            # Soft pentatonic minor lead notes
            # (beat_time, frequency)
            melody = [
                (0.0, 220.0), (1.5, 261.6), (2.0, 293.7),
                (4.0, 329.6), (5.5, 392.0), (6.0, 440.0)
            ]
            
            for m_beat, m_freq in melody:
                d_beat = current_beat - m_beat
                if 0.0 <= d_beat < 2.0:
                    mel_env = math.exp(-d_beat * 3.0)
                    # Smooth triangle wave
                    mel_wave = 2.0 * abs(2.0 * ((m_freq * t) % 1.0) - 1.0) - 1.0
                    # Add simple delay effect (echo)
                    if d_beat > 0.5:
                        mel_wave += 0.4 * (2.0 * abs(2.0 * ((m_freq * (t - 0.5)) % 1.0) - 1.0) - 1.0)
                    sample_value += 0.15 * mel_wave * mel_env
                    break
            
            # --- 3. Percussion ---
            # Kick drum on beats 0 and 4
            if int(current_beat) % 4 == 0:
                kick_t = beat_fraction * beat_duration
                if kick_t < 0.2:
                    kick_env = math.exp(-kick_t * 15.0)
                    kick_freq = 110.0 * math.exp(-kick_t * 25.0)
                    sample_value += 0.35 * math.sin(2.0 * math.pi * kick_freq * kick_t) * kick_env
                    
            # Snare/Noisy Click on beats 2 and 6
            if int(current_beat) % 4 == 2:
                snare_t = beat_fraction * beat_duration
                if snare_t < 0.1:
                    snare_env = math.exp(-snare_t * 20.0)
                    noise = random.uniform(-1.0, 1.0)
                    # Soft bandpass feel
                    sample_value += 0.14 * noise * snare_env
                    
            # Hi-hat tick on eighth notes (every 0.5 beats)
            hat_idx = int(current_beat * 2.0)
            hat_fraction = (current_beat * 2.0) - hat_idx
            hat_t = hat_fraction * (beat_duration / 2.0)
            # Play on offbeats mainly
            if hat_idx % 2 == 1 and hat_t < 0.02:
                hat_env = math.exp(-hat_t * 100.0)
                noise = random.uniform(-1.0, 1.0)
                sample_value += 0.05 * noise * hat_env
                
            # Master volume control and hard clipping
            sample_value = max(-1.0, min(1.0, sample_value))
            val = int(sample_value * 32767.0)
            buffer.extend(struct.pack('<h', val))
            
        return pygame.mixer.Sound(buffer=buffer)
