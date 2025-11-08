import cv2
import sqlite3
from cryptography.fernet import Fernet
import datetime

# ---------- Security Key ----------
key = b'F4Wj8bYcQdZrFx19Kk_1zThV6d14WZt_hsqe2nF5Bgk='
cipher = Fernet(key)

# ---------- Database Setup ----------
conn = sqlite3.connect("retina_data.db")
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_name TEXT,
    image_path TEXT,
    encrypted_result TEXT,
    normal_score INTEGER,
    rd_score INTEGER,
    timestamp TEXT
)
""")
conn.commit()

# ---------- Step 0: Ask for Patient Name ----------
patient_name = input("👤 Enter Patient Name: ").strip()
if patient_name == "":
    patient_name = "Unknown_Patient"

# ---------- Step 1: Load Reference Images ----------
print("🔍 Loading reference images...")
normal_ref = cv2.imread("normal_ref.jpg", 0)
rd_ref = cv2.imread("rd_ref.jpg", 0)

if normal_ref is None or rd_ref is None:
    print("❌ ERROR: Reference images not found! Place normal_ref.jpg and rd_ref.jpg in same folder.")
    exit()

orb = cv2.ORB_create()
kp1, des1 = orb.detectAndCompute(normal_ref, None)
kp2, des2 = orb.detectAndCompute(rd_ref, None)

# ---------- Step 2: Show Camera Feed for 10 sec ----------
cap = cv2.VideoCapture(0)
print("📸 Camera ON... showing live feed for 10 seconds")

timer = 0
frame = None
while timer < 10:
    ret, frame = cap.read()
    if not ret:
        continue
    cv2.imshow("Camera Feed (Capturing in 10s)", frame)
    if cv2.waitKey(100) & 0xFF == ord('q'):
        break
    timer += 0.1
cap.release()
cv2.destroyAllWindows()

# ---------- Step 3: Save Captured Image ----------
filename = f"{patient_name}_eye.jpg"
cv2.imwrite(filename, frame)
print(f"✅ Image captured and saved as {filename}")

# ---------- Step 4: Compare with References ----------
test_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
kp3, des3 = orb.detectAndCompute(test_gray, None)

bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

matches_normal = bf.match(des1, des3)
matches_rd = bf.match(des2, des3)

score_normal = len(matches_normal)
score_rd = len(matches_rd)

print(f"📊 Normal Score: {score_normal}")
print(f"📊 RD Score: {score_rd}")

# ---------- Step 5: AI Result ----------
if score_normal > score_rd:
    result = "No Retinal Disease"
else:
    result = "Possible Retinal Detachment"

print("🤖 AI Result:", result)

# ---------- Step 6: Store Securely in DB ----------
encrypted_result = cipher.encrypt(result.encode())
timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

cursor.execute("""
INSERT INTO results (patient_name, image_path, encrypted_result, normal_score, rd_score, timestamp)
VALUES (?, ?, ?, ?, ?, ?)
""", (patient_name, filename, encrypted_result.decode(), score_normal, score_rd, timestamp))
conn.commit()
conn.close()

print("✅ Data stored securely in DB")
