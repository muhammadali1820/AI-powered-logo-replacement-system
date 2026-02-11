"""
SIMPLE LOGO REPLACEMENT PIPELINE
Fixed version - Function definition at top
"""

import streamlit as st
import cv2
import numpy as np
from PIL import Image
import os
import io

# ==================== HELPER FUNCTION (FIRST!) ====================
def place_logo_simple(original_image, logo_area, logo_path=None):
    """Simple logo placement function - DEFINED AT TOP"""
    try:
        # Convert to numpy
        original_np = np.array(original_image)
        
        x, y, w, h = logo_area
        
        # If no logo file, create colored box
        if logo_path is None or not os.path.exists(logo_path):
            result = original_np.copy()
            # Draw colored rectangle
            cv2.rectangle(result, (x, y), (x+w, y+h), (0, 0, 255), -1)  # Red fill
            # Add text
            text = "LOGO" if logo_path is None else os.path.basename(logo_path).replace('.png', '')
            text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 1, 2)[0]
            text_x = x + (w - text_size[0]) // 2
            text_y = y + (h + text_size[1]) // 2
            cv2.putText(result, text, (text_x, text_y), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            return result
        
        # Load logo
        logo_img = Image.open(logo_path)
        logo_np = np.array(logo_img)
        
        # Resize logo to fit area (80% of area size)
        logo_width = int(w * 0.8)
        logo_height = int(logo_width * (logo_np.shape[0] / logo_np.shape[1]))
        
        # If too tall, adjust
        if logo_height > h * 0.8:
            logo_height = int(h * 0.8)
            logo_width = int(logo_height * (logo_np.shape[1] / logo_np.shape[0]))
        
        # Resize logo
        logo_resized = cv2.resize(logo_np, (logo_width, logo_height))
        
        # Calculate center position
        x_center = x + (w - logo_width) // 2
        y_center = y + (h - logo_height) // 2
        
        # Place logo
        result = original_np.copy()
        
        if logo_resized.shape[2] == 4:  # RGBA
            logo_rgb = logo_resized[:, :, :3]
            alpha = logo_resized[:, :, 3] / 255.0
            
            target = result[y_center:y_center+logo_height, x_center:x_center+logo_width]
            for c in range(3):
                target[:, :, c] = target[:, :, c] * (1 - alpha) + logo_rgb[:, :, c] * alpha
            result[y_center:y_center+logo_height, x_center:x_center+logo_width] = target
        else:  # RGB
            result[y_center:y_center+logo_height, x_center:x_center+logo_width] = logo_resized
        
        return result
        
    except Exception as e:
        # Fallback: draw rectangle
        original_np = np.array(original_image)
        x, y, w, h = logo_area
        cv2.rectangle(original_np, (x, y), (x+w, y+h), (255, 0, 0), 3)
        return original_np

# ==================== PAGE SETUP ====================
st.set_page_config(page_title="Logo Pipeline", layout="wide")
st.title("🎯 Logo Replacement Pipeline")
st.write("Simple 4-step process")

# ==================== SESSION STATE ====================
if 'step' not in st.session_state:
    st.session_state.step = 1
if 'original_image' not in st.session_state:
    st.session_state.original_image = None
if 'result_image' not in st.session_state:
    st.session_state.result_image = None

# ==================== SIDEBAR ====================
st.sidebar.title("📋 Steps")

# Step selection
step_option = st.sidebar.radio(
    "Select Step:",
    ["1️⃣ Upload Image", "2️⃣ Select Area", "3️⃣ Choose Logo", "4️⃣ Get Result"],
    index=st.session_state.step-1
)

# Update step based on selection
if step_option == "1️⃣ Upload Image":
    st.session_state.step = 1
elif step_option == "2️⃣ Select Area":
    st.session_state.step = 2
elif step_option == "3️⃣ Choose Logo":
    st.session_state.step = 3
else:
    st.session_state.step = 4

st.sidebar.divider()
st.sidebar.title("✅ File Check")

# Check logos
logo_files = []
if os.path.exists("logos"):
    logo_files = [f for f in os.listdir("logos") if f.endswith('.png')]
    st.sidebar.success(f"Logos found: {len(logo_files)}")
    for logo in logo_files[:4]:
        st.sidebar.write(f"- {logo}")
else:
    st.sidebar.warning("No 'logos' folder")

# ==================== STEP 1: UPLOAD IMAGE ====================
if st.session_state.step == 1:
    st.header("📸 Step 1: Upload Image")
    
    uploaded = st.file_uploader("Choose any image", type=['jpg', 'png', 'jpeg'])
    
    if uploaded:
        # Open image
        image = Image.open(uploaded)
        
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Save to session
        st.session_state.original_image = image
        
        # Show image
        col1, col2 = st.columns([3, 1])
        with col1:
            st.image(image, caption="Your Image", width=500)
        
        with col2:
            st.success("✅ Image loaded!")
            st.write(f"Size: {image.size[0]} x {image.size[1]}")
            
            if st.button("Next → Select Area", type="primary"):
                st.session_state.step = 2
                st.rerun()

# ==================== STEP 2: SELECT AREA ====================
elif st.session_state.step == 2:
    st.header("📍 Step 2: Select Logo Area")
    
    if st.session_state.original_image is None:
        st.warning("Please upload image first")
        if st.button("← Back to Step 1"):
            st.session_state.step = 1
            st.rerun()
    else:
        # Convert to numpy
        image_np = np.array(st.session_state.original_image)
        height, width = image_np.shape[:2]
        
        st.write("Select the area where logo should be placed:")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Coordinates selection
            x = st.slider("Left (X)", 0, width, width//4)
            y = st.slider("Top (Y)", 0, height, height//4)
            w = st.slider("Width", 10, width//2, 200)
            h = st.slider("Height", 10, height//2, 150)
            
            st.write(f"**Selected Area:**")
            st.write(f"- Position: X={x}, Y={y}")
            st.write(f"- Size: {w} x {h} pixels")
        
        with col2:
            # Draw rectangle on image
            display_img = image_np.copy()
            cv2.rectangle(display_img, (x, y), (x+w, y+h), (0, 255, 0), 3)
            cv2.putText(display_img, "LOGO AREA", (x, y-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            st.image(display_img, caption="Selected Area", width=500)
        
        # Save coordinates
        st.session_state.logo_area = (x, y, w, h)
        
        # Navigation buttons
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("← Back to Step 1"):
                st.session_state.step = 1
                st.rerun()
        
        with col_btn2:
            if st.button("Next → Choose Logo", type="primary"):
                st.session_state.step = 3
                st.rerun()

# ==================== STEP 3: CHOOSE LOGO ====================
elif st.session_state.step == 3:
    st.header("🏷️ Step 3: Choose Logo")
    
    if 'logo_area' not in st.session_state:
        st.warning("Please select area first")
        if st.button("← Back to Step 2"):
            st.session_state.step = 2
            st.rerun()
    else:
        # Get available logos
        logos = []
        if os.path.exists("logos"):
            logos = [f.replace('.png', '') for f in os.listdir("logos") if f.endswith('.png')]
        
        if not logos:
            st.error("No logos found in 'logos/' folder")
            logos = ["coca_cola", "fanta", "sprite", "dew"]
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Logo selection
            selected_logo = st.selectbox("Select logo:", logos)
            st.session_state.selected_logo = selected_logo
            
            # Logo preview
            logo_path = f"logos/{selected_logo}.png"
            if os.path.exists(logo_path):
                logo_img = Image.open(logo_path)
                st.image(logo_img, caption=f"Selected: {selected_logo}", width=300)
            else:
                st.warning(f"File not found: {logo_path}")
                # Create a placeholder
                placeholder = np.zeros((200, 200, 3), dtype=np.uint8)
                placeholder[:] = [255, 0, 0]  # Red color
                cv2.putText(placeholder, selected_logo, (20, 100), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                st.image(placeholder, caption="Placeholder", width=300)
        
        with col2:
            # Area info
            x, y, w, h = st.session_state.logo_area
            st.write("**Area Information:**")
            st.write(f"- Position: X={x}, Y={y}")
            st.write(f"- Size: {w} x {h} pixels")
            st.write(f"- Selected Logo: {st.session_state.selected_logo}")
            
            # Process button
            if st.button("🔄 Process Logo Placement", type="primary"):
                with st.spinner("Placing logo..."):
                    # Place logo
                    result = place_logo_simple(
                        st.session_state.original_image,
                        st.session_state.logo_area,
                        logo_path if os.path.exists(logo_path) else None
                    )
                    
                    st.session_state.result_image = result
                    st.success("✅ Logo placed successfully!")
                    
                    # Auto go to next step
                    st.session_state.step = 4
                    st.rerun()
        
        # Navigation
        if st.button("← Back to Step 2"):
            st.session_state.step = 2
            st.rerun()

# ==================== STEP 4: RESULT ====================
elif st.session_state.step == 4:
    st.header("✅ Step 4: Final Result")
    
    if st.session_state.result_image is None:
        st.warning("Please process logo first")
        if st.button("← Back to Step 3"):
            st.session_state.step = 3
            st.rerun()
    else:
        col1, col2 = st.columns(2)
        
        with col1:
            st.image(st.session_state.original_image, caption="Before", width=400)
        
        with col2:
            st.image(st.session_state.result_image, caption="After Logo Placement", width=400)
        
        st.success(f"✅ Logo '{st.session_state.selected_logo}' placed successfully!")
        
        # Download
        buf = io.BytesIO()
        result_pil = Image.fromarray(st.session_state.result_image)
        result_pil.save(buf, format='PNG')
        
        st.download_button(
            "📥 Download Result Image",
            data=buf.getvalue(),
            file_name="logo_result.png",
            mime="image/png"
        )
        
        # Restart button
        if st.button("🔄 Start New Process", type="primary"):
            # Clear everything
            st.session_state.step = 1
            st.session_state.original_image = None
            st.session_state.result_image = None
            if 'logo_area' in st.session_state:
                del st.session_state.logo_area
            if 'selected_logo' in st.session_state:
                del st.session_state.selected_logo
            
            st.rerun()

# ==================== RUN APP ====================
if __name__ == "__main__":
    # Check if logos folder exists
    if not os.path.exists("logos"):
        st.warning("Creating 'logos' folder...")
        os.makedirs("logos", exist_ok=True)
        st.info("Please add logo PNG files to the 'logos' folder")
    
    # Display instructions if no logos
    logo_files = [f for f in os.listdir("logos") if f.endswith('.png')] if os.path.exists("logos") else []
    if not logo_files:
        st.info("""
        **Instructions:**
        1. Add PNG logo files to the 'logos/' folder
        2. Supported logos: coca_cola.png, fanta.png, sprite.png, dew.png
        3. The system will work even without logos (uses placeholder)
        """)