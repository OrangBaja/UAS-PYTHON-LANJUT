# ================= IMPORT =================
from machine import Pin, ADC
import time
import network
import urequests

# ================= WIFI =================
class WiFiManager:
    def __init__(self, ssid, password):
        self.ssid = ssid
        self.password = password

    def connect(self):
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        wlan.connect(self.ssid, self.password)

        print("Connecting WiFi...")
        while not wlan.isconnected():
            time.sleep(0.5)

        print("WiFi Connected:", wlan.ifconfig())


# ================= THINGSPEAK =================
class ThingSpeak:
    def __init__(self, api_key):
        self.api_key = api_key
        self.url = "https://api.thingspeak.com/update"
        self.last_send = time.time()

    def send(self, light, lamp_state, mode):
        if time.time() - self.last_send < 15:
            return

        data = {
            "api_key": self.api_key,
            "field1": light,
            "field2": int(lamp_state),
            "field3": 1 if mode == "AUTO" else 0
        }

        try:
            r = urequests.post(self.url, json=data)
            r.close()
            self.last_send = time.time()
            print("ThingSpeak: Sent")
        except:
            print("ThingSpeak: Failed")


# ================= SENSOR =================
class LDRSensor:
    def __init__(self, pin):
        self.adc = ADC(Pin(pin))
        self.adc.atten(ADC.ATTN_11DB)

    def read(self):
        return self.adc.read()


# ================= ACTUATOR =================
class Lamp:
    def __init__(self, pin):
        self.pin = Pin(pin, Pin.OUT)
        self.state = False

    def on(self):
        self.pin.value(1)
        self.state = True

    def off(self):
        self.pin.value(0)
        self.state = False

    def toggle(self):
        self.off() if self.state else self.on()


# ================= BUTTON (NON BLOCKING) =================
class Button:
    def __init__(self, pin, long_press_ms=1000):
        self.btn = Pin(pin, Pin.IN, Pin.PULL_UP)
        self.long_press_ms = long_press_ms
        self.last_state = 1
        self.press_time = 0

    def update(self):
        state = self.btn.value()

        if self.last_state == 1 and state == 0:
            self.press_time = time.ticks_ms()

        elif self.last_state == 0 and state == 1:
            duration = time.ticks_diff(time.ticks_ms(), self.press_time)
            self.last_state = state
            return "LONG" if duration >= self.long_press_ms else "SHORT"

        self.last_state = state
        return None


# ================= CONTROLLER =================
class SmartLamp:
    def __init__(self, ldr, lamp, button, cloud, threshold=2000):
        self.ldr = ldr
        self.lamp = lamp
        self.button = button
        self.cloud = cloud
        self.threshold = threshold
        self.mode = "AUTO"

    def toggle_mode(self):
        self.mode = "MANUAL" if self.mode == "AUTO" else "AUTO"
        print("MODE CHANGED TO:", self.mode)

    def update(self):
        action = self.button.update()

        if action == "LONG":
            self.toggle_mode()

        if self.mode == "AUTO":
            light = self.ldr.read()
            if light < self.threshold:
                self.lamp.on()
            else:
                self.lamp.off()

        else:  # MANUAL
            light = self.ldr.read()
            if action == "SHORT":
                self.lamp.toggle()

        print(
            "Light:", light,
            "| Lamp:", "ON" if self.lamp.state else "OFF",
            "| Mode:", self.mode
        )

        self.cloud.send(light, self.lamp.state, self.mode)


# ================= MAIN =================
wifi = WiFiManager("Wokwi-GUEST", "")
wifi.connect()

thingspeak = ThingSpeak("ZQXP2UB3JB9XGCY0")

ldr = LDRSensor(34)
lamp = Lamp(2)
button = Button(15)

system = SmartLamp(ldr, lamp, button, thingspeak)

while True:
    system.update()
    time.sleep_ms(50)
