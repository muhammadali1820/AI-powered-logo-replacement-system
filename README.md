# Smart Logo Replacement System

A comprehensive suite of Streamlit applications for intelligent logo replacement with multiple approaches including manual selection, automatic detection, and background restoration.

## 🚀 Features

- **Multiple Approaches**: Choose from 4 different methods for logo replacement
- **Manual Selection**: Precise area selection with sliders
- **Automatic Detection**: YOLO-based object detection for fridges
- **SAM Integration**: Segment Anything Model for advanced segmentation
- **Background Restoration**: Content-aware background filling
- **Location-Based Suggestions**: Auto-detect user's country and suggest relevant brands
- **Multi-format Support**: PNG, JPG, JPEG with transparency handling
- **Real-time Preview**: Instant visualization of changes
- **Batch Processing**: Process multiple images efficiently

## 🛠️ Technologies Used

- **Streamlit**: Interactive web interface
- **OpenCV**: Computer vision operations
- **PIL (Pillow)**: Image processing
- **NumPy**: Numerical computations
- **YOLOv8**: Object detection
- **Segment Anything Model (SAM)**: Advanced segmentation
- **PyTorch**: Deep learning framework

## 📁 Project Structure

```
fridge_logo_replacer/
├── main_app.py           # Main application with manual selection
├── simple_app.py         # YOLO-based automatic detection
├── sam_app.py           # SAM-based segmentation
├── complete_pipeline.py # Step-by-step pipeline
├── background_restoration.py # Advanced background restoration
├── test_location_system.py # Location detection testing
├── requirements.txt     # Dependencies
├── yolov8n.pt          # YOLO model file
├── country_logo_mapping.json # Country-brand mappings
├── mask_coordinates.json # Predefined coordinates
├── fixed_mask_data.json # Fixed mask data
├── config/             # Configuration files
├── images/             # Sample images
├── logos/              # Logo files
├── models/             # ML models (SAM model)
├── outputs/            # Generated results
└── README.md
```

## 📋 Prerequisites

- Python 3.8+
- pip package manager

## 📦 Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd fridge_logo_replacer
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Download required models:
   - YOLOv8 model: `yolov8n.pt` (automatically downloaded if not present)
   - SAM model: Download `sam_vit_h_4b8939.pth` from [Meta's SAM model zoo](https://dl.fbaipublicfiles.com/segment_anything/sam_vit_h_4b8939.pth) and place in the `models/` folder

## 🚀 Usage

### Main Application (Manual Selection)
```bash
streamlit run main_app.py
```

### Simple Application (YOLO Detection)
```bash
streamlit run simple_app.py
```

### SAM Application (Advanced Segmentation)
```bash
streamlit run sam_app.py
```

### Complete Pipeline
```bash
streamlit run complete_pipeline.py
```

### Background Restoration
```bash
streamlit run background_restoration.py
```

## 🎯 Applications

### 1. main_app.py
- Manual area selection with sliders
- Location-based logo suggestions
- Multiple download formats
- Transparent PNG support

### 2. simple_app.py
- Automatic fridge detection using YOLO
- Full-area logo coverage
- Aspect ratio preservation

### 3. sam_app.py
- Segment Anything Model integration
- Numbered segment selection
- Advanced segmentation capabilities

### 4. complete_pipeline.py
- Step-by-step guided workflow
- Simple 4-step process
- Session state management

### 5. background_restoration.py
- Content-aware background restoration
- Natural logo blending
- Advanced alpha blending techniques

## 🏷️ Logo Preparation

Add your logo files to the `logos/` folder in PNG format. The system supports transparent backgrounds for better integration.

Example logo names:
- `coca_cola.png`
- `pepsi.png`
- `sprite.png`
- `fanta.png`

## 🌍 Country-Logo Mapping

The system includes a country-logo mapping system in `country_logo_mapping.json`:
- PK (Pakistan) → Coca Cola
- US (USA) → Pepsi
- GB (UK) → Sprite
- AE (UAE) → Fanta
- IN (India) → Dew
- SA (Saudi Arabia) → Coca Cola
- CA (Canada) → Pepsi
- AU (Australia) → Sprite

## 📊 Supported Formats

- Input: JPG, JPEG, PNG
- Output: PNG, JPEG
- Transparency: PNG with alpha channels supported

## 🔧 Customization

### Adding New Logos
1. Place your logo files in the `logos/` folder
2. Ensure they are in PNG format with transparent backgrounds for best results
3. Update `country_logo_mapping.json` if needed

### Modifying Country-Logo Mapping
Edit `country_logo_mapping.json` to customize which logos are suggested for different countries.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🐛 Issues

If you encounter any issues, please open an issue on GitHub with:
- Detailed description of the problem
- Steps to reproduce
- Expected vs actual behavior
- Screenshots if applicable

## 🙏 Acknowledgments

- YOLOv8 for object detection capabilities
- Meta's Segment Anything Model for advanced segmentation
- Streamlit for the web application framework
- OpenCV for computer vision operations