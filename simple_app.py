import streamlit as st
import cv2
import numpy as np
from PIL import Image
import io
import os
from ultralytics import YOLO

# Page setup
st.set_page_config(page_title="Smart Logo Replacer", layout="wide")
st.title("🏠 Smart Fridge Logo Replacement")
st.write("Fixed Image Format - No Errors!")

# Load YOLO model
@st.cache_resource
def load_model():
    try:
        model = YOLO('yolov8n.pt')
        st.success("✅ Model loaded successfully!")
        return model
    except Exception as e:
        st.error(f"Model error: {e}")
        return None

def convert_to_rgb(image):
    """Convert image to RGB format - FIX FOR YOLO"""
    if isinstance(image, Image.Image):
        if image.mode == 'RGBA':
            # Create white background and paste RGBA image
            background = Image.new('RGB', image.size, (255, 255, 255))
            background.paste(image, mask=image.split()[-1])  # Use alpha channel as mask
            return background
        else:
            return image.convert('RGB')
    else:
        # If numpy array
        if len(image.shape) == 3 and image.shape[2] == 4:
            # RGBA to RGB conversion
            rgb = image[:, :, :3]
            alpha = image[:, :, 3:4] / 255.0
            background = np.ones_like(rgb) * 255
            rgb = (rgb * alpha + background * (1 - alpha)).astype(np.uint8)
            return rgb
        return image

def detect_fridge_simple(image_np, model):
    """Simple fridge detection with RGB conversion"""
    # Convert to RGB for YOLO
    rgb_image = convert_to_rgb(image_np)
    
    results = model(rgb_image, conf=0.25)
    
    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            class_name = model.names[class_id].lower()
            confidence = float(box.conf[0])
            
            st.write(f"Detected: {class_name} ({confidence:.2f})")
            
            if 'refrigerator' in class_name or 'fridge' in class_name:
                bbox = box.xyxy[0].cpu().numpy()
                return [int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])]
    
    return None

def place_logo_full_area(original_image, fridge_bbox, logo_image):
    """Logo placement - FULL AREA COVERAGE"""
    try:
        original_np = np.array(original_image)
        logo_np = np.array(logo_image)
        
        x1, y1, x2, y2 = fridge_bbox
        
        # Fridge area dimensions
        fridge_width = x2 - x1
        fridge_height = y2 - y1
        
        st.write(f"📏 Fridge Area: {fridge_width} x {fridge_height} pixels")
        
        # Logo size - 90% of fridge area (almost full coverage)
        logo_width = int(fridge_width * 0.90)   # Increased from 40% to 90%
        logo_height = int(fridge_height * 0.80) # 80% height coverage
        
        # Maintain logo aspect ratio
        logo_aspect = logo_np.shape[1] / logo_np.shape[0]  # width/height
        bbox_aspect = fridge_width / fridge_height
        
        if logo_aspect > bbox_aspect:
            # Logo is wider than fridge area
            logo_width = int(fridge_width * 0.90)
            logo_height = int(logo_width / logo_aspect)
        else:
            # Logo is taller than fridge area
            logo_height = int(fridge_height * 0.80)
            logo_width = int(logo_height * logo_aspect)
        
        st.write(f"🎨 Logo Size: {logo_width} x {logo_height} pixels")
        
        # Handle RGBA vs RGB
        if logo_np.shape[2] == 4:  # RGBA image
            # Convert RGBA to RGB with transparency
            logo_rgb = logo_np[:, :, :3]
            alpha = logo_np[:, :, 3] / 255.0
            
            # Resize logo and alpha channel
            logo_resized = cv2.resize(logo_rgb, (logo_width, logo_height))
            alpha_resized = cv2.resize(alpha, (logo_width, logo_height))
            
            # Center position
            x_center = x1 + (fridge_width - logo_width) // 2
            y_center = y1 + (fridge_height - logo_height) // 2
            
            # Ensure within bounds
            if y_center + logo_height > original_np.shape[0]:
                y_center = original_np.shape[0] - logo_height - 5
            if x_center + logo_width > original_np.shape[1]:
                x_center = original_np.shape[1] - logo_width - 5
            if y_center < 0:
                y_center = 5
            if x_center < 0:
                x_center = 5
            
            st.write(f"📍 Logo Position: X={x_center}, Y={y_center}")
            
            # Blend logo with background
            result = original_np.copy()
            target_area = result[y_center:y_center+logo_height, x_center:x_center+logo_width]
            
            # Alpha blending
            for c in range(3):
                target_area[:, :, c] = (
                    target_area[:, :, c] * (1 - alpha_resized) + 
                    logo_resized[:, :, c] * alpha_resized
                )
            
            result[y_center:y_center+logo_height, x_center:x_center+logo_width] = target_area
            
        else:  # RGB image
            # Simple resize and replace
            logo_resized = cv2.resize(logo_np, (logo_width, logo_height))
            
            # Center position
            x_center = x1 + (fridge_width - logo_width) // 2
            y_center = y1 + (fridge_height - logo_height) // 2
            
            # Ensure within bounds
            if y_center + logo_height > original_np.shape[0]:
                y_center = original_np.shape[0] - logo_height - 5
            if x_center + logo_width > original_np.shape[1]:
                x_center = original_np.shape[1] - logo_width - 5
            
            st.write(f"📍 Logo Position: X={x_center}, Y={y_center}")
            
            # Place logo
            result = original_np.copy()
            result[y_center:y_center+logo_height, x_center:x_center+logo_width] = logo_resized
        
        return result
        
    except Exception as e:
        st.error(f"Logo placement error: {e}")
        return np.array(original_image)

def main():
    model = load_model()
    if model is None:
        st.error("❌ Model load nahi hua! Please check yolov8n.pt file")
        return
    
    st.header("📸 Step 1: Upload Fridge Image")
    uploaded_file = st.file_uploader("Choose image...", type=['jpg', 'jpeg', 'png'], key="image_upload")
    
    if uploaded_file:
        image = Image.open(uploaded_file)
        
        # Convert to RGB if needed
        if image.mode == 'RGBA':
            st.info("🔄 Converting RGBA image to RGB for detection...")
            image_rgb = convert_to_rgb(image)
            image_np = np.array(image_rgb)
            display_image = image_rgb  # For display
        else:
            image_np = np.array(image)
            display_image = image
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Original Image")
            st.image(display_image, use_column_width=True)
            st.write(f"Image Format: {image.mode}")
        
        with col2:
            st.subheader("🔍 Detection Results")
            
            # Auto detection
            fridge_bbox = detect_fridge_simple(image_np, model)
            
            if fridge_bbox:
                st.success("✅ Fridge Detected Automatically!")
                
                # Show detection
                detected_img = image_np.copy()
                x1, y1, x2, y2 = fridge_bbox
                cv2.rectangle(detected_img, (x1, y1), (x2, y2), (0, 255, 0), 3)
                cv2.putText(detected_img, "FRIDGE", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                st.image(detected_img, caption="Auto-Detected Fridge", use_column_width=True)
                
                bbox_to_use = fridge_bbox
                
            else:
                st.warning("❌ Fridge not detected automatically")
                st.info("Using manual selection...")
                
                # Manual coordinates with better defaults
                st.write("### 🎯 Manual Area Selection")
                st.info("Adjust these numbers to cover the EXACT area where you want logo")
                
                col_a, col_b = st.columns(2)
                with col_a:
                    x = st.slider("Left Position", 0, image_np.shape[1], 100)
                    y = st.slider("Top Position", 0, image_np.shape[0], 100)
                with col_b:
                    w = st.slider("Width", 50, image_np.shape[1], 400)
                    h = st.slider("Height", 50, image_np.shape[0], 300)
                
                manual_bbox = [x, y, x+w, y+h]
                
                # Show manual area with size info
                manual_img = image_np.copy()
                cv2.rectangle(manual_img, (x, y), (x+w, y+h), (255, 0, 0), 3)
                cv2.putText(manual_img, f"MANUAL AREA: {w}x{h}", (x, y-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
                st.image(manual_img, caption=f"Selected Area: {w} x {h} pixels", use_column_width=True)
                
                bbox_to_use = manual_bbox
            
            # Logo section
            st.subheader("🎨 Step 2: Upload Logo")
            logo_file = st.file_uploader("Choose logo (PNG recommended)...", type=['png', 'jpg', 'jpeg'], key="logo_upload")
            
            if logo_file:
                logo_img = Image.open(logo_file)
                
                st.write("### Preview")
                col_logo1, col_logo2 = st.columns(2)
                
                with col_logo1:
                    st.image(logo_img, caption="Your Logo", use_column_width=True)
                    st.write(f"Original Logo Size: {logo_img.size[0]} x {logo_img.size[1]}")
                    st.write(f"Logo Format: {logo_img.mode}")
                
                # Use original image (not converted) for final result
                final_base_image = np.array(image)  # Original with transparency if any
                
                # Place logo
                with st.spinner("Placing logo with full coverage..."):
                    final_image = place_logo_full_area(final_base_image, bbox_to_use, logo_img)
                
                with col_logo2:
                    st.image(final_image, caption="Final Result - Full Coverage", use_column_width=True)
                
                # Download
                buf = io.BytesIO()
                final_pil = Image.fromarray(final_image)
                final_pil.save(buf, format='PNG')
                
                st.download_button(
                    "📥 Download Final Image", 
                    buf.getvalue(), 
                    "fridge_with_logo.png",
                    "image/png"
                )
                
                st.balloons()
                st.success("🎉 Logo Successfully Placed with Full Coverage!")

# Sidebar
st.sidebar.title("🎯 How to Use")
st.sidebar.write("""
1. **Upload** fridge image
2. **Adjust manual area** to cover exact logo spot
3. **Upload** logo 
4. **Logo will cover 90%** of selected area
5. **Download** final image
""")

st.sidebar.title("⚠️ Fixed Issues")
st.sidebar.write("""
- ✅ RGBA to RGB conversion for YOLO
- ✅ Better image format handling
- ✅ Full logo coverage (90% width, 80% height)
- ✅ Aspect ratio maintained
""")

if __name__ == "__main__":
    main()