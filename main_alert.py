import RPi.GPIO as GPIO
import time

# 1. GPIO 핀 매핑 (BCM 기준)
TRIG = 23        # 물리 16번
ECHO = 24        # 물리 18번
LED_GREEN = 17   # 물리 11번
LED_YELLOW = 27  # 물리 13번
LED_RED = 22     # 물리 15번
BUZZER = 18      # 물리 12번

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

GPIO.setup(TRIG, GPIO.OUT)
GPIO.setup(ECHO, GPIO.IN)

for pin in [LED_GREEN, LED_YELLOW, LED_RED, BUZZER]:
    GPIO.setup(pin, GPIO.OUT)
    GPIO.output(pin, GPIO.LOW)

# 부저 PWM 초기화 (주파수 2000Hz)
buzzer_pwm = GPIO.PWM(BUZZER, 2000)
buzzer_pwm.start(0)

def measure_distance():
    GPIO.output(TRIG, GPIO.LOW)
    time.sleep(0.000002)
    GPIO.output(TRIG, GPIO.HIGH)
    time.sleep(0.00001)  # 10us 트리거 신호
    GPIO.output(TRIG, GPIO.LOW)

    timeout = time.time() + 0.04
    pulse_start = time.time()
    while GPIO.input(ECHO) == 0:
        pulse_start = time.time()
        if pulse_start > timeout:
            return None

    timeout = time.time() + 0.04
    pulse_end = time.time()
    while GPIO.input(ECHO) == 1:
        pulse_end = time.time()
        if pulse_end > timeout:
            return None

    pulse_duration = pulse_end - pulse_start
    distance = (pulse_duration * 34000) / 2
    return round(distance, 1)

# 비프음/깜빡임 주기 제어를 위한 상태 변수
last_toggle_time = time.time()
toggle_state = False

try:
    print("=== 초음파 기반 실시간 안전 경보 시스템 가동 (종료: Ctrl + C) ===")
    while True:
        now = time.time()
        dist = measure_distance()

        if dist is None:
            dist = 999.0

        # [1] 안전 구간: 30cm 이상
        if dist >= 30.0:
            status = "안전 구간"
            GPIO.output(LED_GREEN, GPIO.HIGH)
            GPIO.output(LED_YELLOW, GPIO.LOW)
            GPIO.output(LED_RED, GPIO.LOW)
            buzzer_pwm.ChangeDutyCycle(0)
            toggle_state = False

        # [2] 주의 구간: 15cm 이상 ~ 30cm 미만 (황색 점등 + 0.5초 간격 비프음)
        elif 15.0 <= dist < 30.0:
            status = "주의 구간"
            GPIO.output(LED_GREEN, GPIO.LOW)
            GPIO.output(LED_YELLOW, GPIO.HIGH)
            GPIO.output(LED_RED, GPIO.LOW)

            if now - last_toggle_time >= 0.5:
                toggle_state = not toggle_state
                last_toggle_time = now
            buzzer_pwm.ChangeDutyCycle(50 if toggle_state else 0)

        # [3] 경고 구간: 5cm 이상 ~ 15cm 미만 (적색 깜빡임 + 0.1초 간격 빠른 비프음)
        elif 5.0 <= dist < 15.0:
            status = "경고 구간"
            GPIO.output(LED_GREEN, GPIO.LOW)
            GPIO.output(LED_YELLOW, GPIO.LOW)

            if now - last_toggle_time >= 0.1:
                toggle_state = not toggle_state
                last_toggle_time = now
            GPIO.output(LED_RED, GPIO.HIGH if toggle_state else GPIO.LOW)
            buzzer_pwm.ChangeDutyCycle(50 if toggle_state else 0)

        # [4] 위험 구간: 5cm 미만 (적색 연속 점등 + 부저 연속 출력)
        else:
            status = "위험 구간"
            GPIO.output(LED_GREEN, GPIO.LOW)
            GPIO.output(LED_YELLOW, GPIO.LOW)
            GPIO.output(LED_RED, GPIO.HIGH)
            buzzer_pwm.ChangeDutyCycle(50)

        print(f"[{status}] 거리: {dist if dist < 999 else '측정범위 초과'} cm")
        time.sleep(0.1)

except KeyboardInterrupt:
    print("\n시스템을 안전하게 종료합니다.")
finally:
    buzzer_pwm.stop()
    GPIO.cleanup()
