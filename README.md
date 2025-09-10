# AI-Based Online Exam Proctoring System

## 📌 Overview
The **AI-Based Online Exam Proctoring System** is a real-time application that uses artificial intelligence and computer vision to monitor students during online exams. The system automatically detects suspicious activities such as multiple people in the frame, eye movement, head pose changes, and unusual sounds, ensuring exam integrity in remote settings.

## ✨ Key Features
- **Real-time Face Detection** using OpenCV & Dlib
- **Eye Gaze & Blink Detection** to track student attention
- **Head Pose Estimation** to detect looking away or cheating attempts
- **YOLO-based Object Detection** to identify unauthorized items
- **Audio Monitoring with PyAudio** to detect background noises
- **Activity Logging**: Automatically records all suspicious activities in `activity.txt`
- **Full-Stack Integration** with Flask backend, HTML/CSS/JS frontend, and SQL database

## 🛠 Tech Stack
**Backend:** Python, Flask  
**AI/ML:** OpenCV, Dlib, YOLO, PyAudio  
**Frontend:** HTML, CSS, JavaScript  
**Database:** SQL  
**Other Tools:** NumPy, Pandas, Matplotlib (for analytics)

## 🏗 System Architecture
```
+-------------------+       +----------------+       +---------------+
|  Webcam / Audio   | --->  |  AI Processing | --->  |  Alert & Logs  |
+-------------------+       +----------------+       +---------------+
         |                        |                         |
         v                        v                         v
   Face Detection         Eye/Mouth Detection          Activity Log File
   Head Pose Estimation    YOLO Object Detection        SQL Database
         |                        |                         |
         +------------------- Web UI (Flask) ----------------+
```

## 🚀 Getting Started
### 1. Clone the Repository
```bash
git clone https://github.com/krishnakumaragrawal/Artificial-Intelligence-based-Online-Exam-Proctoring-System.git
cd Artificial-Intelligence-based-Online-Exam-Proctoring-System
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Application
```bash
python app.py
```
Access the system at `http://127.0.0.1:5000`

## 📂 Project Structure
```
├── app.py                # Main Flask application
├── detection/            # AI detection scripts
├── templates/            # HTML templates for frontend
├── static/               # CSS, JS, and images
├── activity.txt          # Logs for suspicious activities
├── requirements.txt      # Required dependencies
└── README.md             # Project documentation
```

## 🎥 Demo
*(Add screenshots or video link here)*

## 📈 Future Improvements
- AI-based anomaly scoring for higher accuracy
- Cloud deployment for real-time remote monitoring
- Live dashboard for analytics & reports
- Multi-language alerts and accessibility features

## 🤝 Contribution
Contributions are welcome! Please fork the repository and submit a pull request.

## 📜 License
This project is licensed under the MIT License.
