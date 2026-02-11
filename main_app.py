"""
🎯 SMART LOGO REPLACEMENT SYSTEM
Single File Solution - All Features in One
"""

import streamlit as st
import cv2
import numpy as np
from PIL import Image
import io
import os
import json
import requests

# ==================== PAGE SETUP ====================
st.set_page_config(
    page_title="Smart Logo Replacer", 
    layout="wide",
    page_icon="🔄"
)

st.title("🔄 Smart Logo Replacement System")
st.write("One platform for all logo replacement needs")

# ==================== SESSION STATE ====================
if 'original_image' not in st.session_state:
    st.session_state.original_image = None
if 'selected_area' not in st.session_state:
    st.session_state.selected_area = None
if 'final_result' not in st.session_state:
    st.session_state.final_result = None

# ==================== HELPER FUNCTIONS ====================
def load_country_mapping():
    """Load country to logo mapping"""
    mapping = {
        "PK": "coca_cola",    # Pakistan
        "US": "pepsi",        # USA
        "GB": "sprite",       # UK
        "AE": "fanta",        # UAE
        "IN": "dew",          # India
        "SA": "coca_cola",    # Saudi Arabia
        "CA": "pepsi",        # Canada
        "AU": "sprite"        # Australia
    }
    return mapping

def get_user_country():
    """Detect user's country from IP"""
    try:
        response = requests.get('https://ipinfo.io/json', timeout=5)
        data = response.json()
        country = data.get('country', 'US')
        return country
    except:
        return 'US'

def suggest_logo_by_country(country_code):
    """Suggest logo based on country"""
    mapping = load_country_mapping()
    return mapping.get(country_code, "coca_cola")

def select_area_manually(image_np):
    """Manual area selection with sliders"""
    height, width = image_np.shape[:2]
    
    st.write("### 🎯 Select Logo Area")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Adjust coordinates:**")
        x = st.slider("Left (X)", 0, width, width//4, key="x_slider")
        y = st.slider("Top (Y)", 0, height, height//4, key="y_slider")
        w = st.slider("Width", 50, width//2, 200, key="w_slider")
        h = st.slider("Height", 50, height//2, 150, key="h_slider")
        
        st.session_state.selected_area = (x, y, w, h)
        
        st.info(f"**Selected Area:**")
        st.write(f"- Position: ({x}, {y})")
        st.write(f"- Size: {w} × {h} pixels")
    
    with col2:
        # Draw rectangle on image
        display_img = image_np.copy()
        cv2.rectangle(display_img, (x, y), (x+w, y+h), (0, 255, 0), 3)
        cv2.putText(display_img, "LOGO AREA", (x, y-10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        st.image(display_img, caption="Selected Area", use_column_width=True)

def replace_logo_clean(original_image, logo_area, logo_path, remove_background=True):
    """
    CLEAN Logo Replacement without white/blurry issues
    """
    try:
        # Convert to numpy
        original_np = np.array(original_image)
        x, y, w, h = logo_area
        
        # Load logo
        if not os.path.exists(logo_path):
            st.error(f"Logo not found: {logo_path}")
            return original_np
        
        logo_img = Image.open(logo_path)
        logo_np = np.array(logo_img)
        
        # Remove old logo (OPTION 1: SIMPLE REMOVAL)
        result = original_np.copy()
        
        if remove_background:
            # Method 1: Sample background color from around the area
            # Get border pixels around the area
            border_size = 5
            border_pixels = []
            
            # Top border
            if y > border_size:
                border_pixels.extend(original_np[y-border_size:y, x:x+w])
            # Bottom border  
            if y+h+border_size < original_np.shape[0]:
                border_pixels.extend(original_np[y+h:y+h+border_size, x:x+w])
            # Left border
            if x > border_size:
                border_pixels.extend(original_np[y:y+h, x-border_size:x])
            # Right border
            if x+w+border_size < original_np.shape[1]:
                border_pixels.extend(original_np[y:y+h, x+w:x+w+border_size])
            
            # Calculate average color
            if border_pixels:
                border_array = np.vstack(border_pixels)
                avg_color = np.median(border_array, axis=0).astype(np.uint8)
                # Fill area with average color
                result[y:y+h, x:x+w] = avg_color
            else:
                # Fallback: light gray
                result[y:y+h, x:x+w] = [240, 240, 240]
        
        # Resize logo to fit area (70% of area size)
        logo_width = int(w * 0.7)
        logo_height = int(logo_width * (logo_np.shape[0] / logo_np.shape[1]))
        
        # If too tall, adjust
        if logo_height > h * 0.7:
            logo_height = int(h * 0.7)
            logo_width = int(logo_height * (logo_np.shape[1] / logo_np.shape[0]))
        
        # Resize logo
        logo_resized = cv2.resize(logo_np, (logo_width, logo_height))
        
        # Calculate center position
        x_center = x + (w - logo_width) // 2
        y_center = y + (h - logo_height) // 2
        
        # Place logo with transparency handling
        if logo_resized.shape[2] == 4:  # RGBA (has transparency)
            logo_rgb = logo_resized[:, :, :3]
            alpha = logo_resized[:, :, 3] / 255.0
            
            # Extract target area
            target = result[y_center:y_center+logo_height, x_center:x_center+logo_width]
            
            # Blend with alpha
            for c in range(3):
                target[:, :, c] = target[:, :, c] * (1 - alpha) + logo_rgb[:, :, c] * alpha
            
            result[y_center:y_center+logo_height, x_center:x_center+logo_width] = target
            
        else:  # RGB (no transparency)
            # Create soft edges for better blending
            soft_mask = create_soft_mask((logo_height, logo_width))
            
            target = result[y_center:y_center+logo_height, x_center:x_center+logo_width]
            for c in range(3):
                target[:, :, c] = target[:, :, c] * (1 - soft_mask) + logo_resized[:, :, c] * soft_mask
            
            result[y_center:y_center+logo_height, x_center:x_center+logo_width] = target
        
        return result
        
    except Exception as e:
        st.error(f"Replacement error: {e}")
        return original_np

def create_soft_mask(size, feather=20):
    """Create soft-edged mask for natural blending"""
    h, w = size
    mask = np.ones((h, w), dtype=np.float32)
    
    # Create gradient edges
    for i in range(feather):
        # Top edge
        mask[i, :] = i / feather
        # Bottom edge
        mask[-(i+1), :] = i / feather
        # Left edge
        mask[:, i] = i / feather
        # Right edge
        mask[:, -(i+1)] = i / feather
    
    return mask

# ==================== SIDEBAR ====================
st.sidebar.title("🎯 Navigation")

app_mode = st.sidebar.radio(
    "Choose Mode:",
    ["📤 Upload Image", "🎯 Select Area", "🔄 Replace Logo", "🌍 Auto Location", "📥 Download"]
)

# ==================== MAIN APP LOGIC ====================
if app_mode == "📤 Upload Image":
    st.header("📸 Step 1: Upload Your Image")
    
    uploaded_file = st.file_uploader(
        "Choose an image with logo to replace...", 
        type=['jpg', 'jpeg', 'png']
    )
    
    if uploaded_file:
        # Load and convert image
        image = Image.open(uploaded_file)
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        st.session_state.original_image = image
        
        col1, col2 = st.columns(2)
        with col1:
            st.image(image, caption="Original Image", use_column_width=True)
        with col2:
            st.success("✅ Image loaded successfully!")
            st.write(f"**Size:** {image.size[0]} × {image.size[1]} pixels")
            st.write(f"**Format:** {image.format if hasattr(image, 'format') else 'Unknown'}")
            
            if st.button("Next → Select Area", type="primary"):
                st.session_state.current_step = "select_area"
                st.rerun()

elif app_mode == "🎯 Select Area" or (st.session_state.get('current_step') == 'select_area'):
    st.header("📍 Step 2: Select Logo Area")
    
    if st.session_state.original_image is None:
        st.warning("Please upload an image first!")
        st.stop()
    
    image = st.session_state.original_image
    image_np = np.array(image)
    
    select_area_manually(image_np)
    
    # Navigation
    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back to Upload"):
            st.session_state.current_step = "upload"
            st.rerun()
    with col2:
        if st.button("Next → Replace Logo", type="primary"):
            st.session_state.current_step = "replace"
            st.rerun()

elif app_mode == "🔄 Replace Logo" or (st.session_state.get('current_step') == 'replace'):
    st.header("🏷️ Step 3: Choose & Replace Logo")
    
    if st.session_state.original_image is None or st.session_state.selected_area is None:
        st.warning("Please complete previous steps first!")
        st.stop()
    
    # Show selected area
    image_np = np.array(st.session_state.original_image)
    x, y, w, h = st.session_state.selected_area
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Logo Selection")
        
        # Get available logos
        logo_files = []
        if os.path.exists("logos"):
            logo_files = [f for f in os.listdir("logos") if f.endswith('.png')]
        
        if not logo_files:
            st.error("No logos found in 'logos/' folder")
            st.info("Please add PNG logo files to the 'logos' folder")
            logo_files = ["coca_cola.png", "pepsi.png", "sprite.png", "fanta.png"]
        
        # Manual logo selection
        selected_logo = st.selectbox("Choose logo manually:", logo_files)
        logo_path = f"logos/{selected_logo}"
        
        # Logo preview
        if os.path.exists(logo_path):
            logo_img = Image.open(logo_path)
            st.image(logo_img, caption=f"Selected: {selected_logo}", width=200)
        else:
            st.warning("Logo file not found")
        
        # Replacement options
        st.subheader("⚙️ Replacement Settings")
        remove_bg = st.checkbox("Remove old logo background", value=True,
                              help="Clear the area before placing new logo")
        blend_strength = st.slider("Blending strength", 0.5, 1.0, 0.9,
                                 help="How strongly to blend the new logo")
    
    with col2:
        # Process button
        if st.button("🔄 Process Logo Replacement", type="primary"):
            with st.spinner("Replacing logo..."):
                # Perform replacement
                result = replace_logo_clean(
                    st.session_state.original_image,
                    st.session_state.selected_area,
                    logo_path,
                    remove_bg
                )
                
                st.session_state.final_result = result
                st.success("✅ Logo replaced successfully!")
            
            # Show comparison
            st.subheader("📊 Before & After")
            comp_col1, comp_col2 = st.columns(2)
            
            with comp_col1:
                st.image(st.session_state.original_image, caption="BEFORE", use_column_width=True)
            with comp_col2:
                st.image(result, caption="AFTER", use_column_width=True)
            
            # Auto-advance to download
            st.session_state.current_step = "download"

elif app_mode == "🌍 Auto Location":
    st.header("🌍 Automatic Location-Based Replacement")
    
    # Detect user location
    st.write("### 📍 Detecting your location...")
    
    with st.spinner("Getting location information..."):
        user_country = get_user_country()
        suggested_logo = suggest_logo_by_country(user_country)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.success(f"**Detected Country:** {user_country}")
        st.info(f"**Suggested Logo:** {suggested_logo}")
        
        # Show country-flag mapping
        st.write("### 🌍 Country-Logo Mapping:")
        mapping = load_country_mapping()
        for country, logo in mapping.items():
            st.write(f"- **{country}** → {logo}")
    
    with col2:
        if st.session_state.original_image and st.session_state.selected_area:
            if st.button("🚀 Apply Suggested Logo", type="primary"):
                logo_path = f"logos/{suggested_logo}.png"
                
                if os.path.exists(logo_path):
                    result = replace_logo_clean(
                        st.session_state.original_image,
                        st.session_state.selected_area,
                        logo_path,
                        True
                    )
                    
                    st.session_state.final_result = result
                    st.image(result, caption="Location-Based Result", use_column_width=True)
                    st.success(f"✅ Applied {suggested_logo} for {user_country}!")
                else:
                    st.error(f"Logo not found: {logo_path}")
        else:
            st.warning("Please complete Steps 1-3 first")

elif app_mode == "📥 Download":
    st.header("📥 Step 5: Download Result")
    
    if st.session_state.final_result is None:
        st.warning("No result to download. Please process an image first!")
        st.stop()
    
    # Show final result
    st.image(st.session_state.final_result, caption="Final Result", use_column_width=True)
    
    # Multiple format options
    st.subheader("📊 Export Options")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # PNG Download
        buf_png = io.BytesIO()
        Image.fromarray(st.session_state.final_result).save(buf_png, format='PNG')
        st.download_button(
            label="📥 Download PNG",
            data=buf_png.getvalue(),
            file_name="logo_replacement_result.png",
            mime="image/png",
            use_column_width=True
        )
    
    with col2:
        # JPEG Download
        buf_jpg = io.BytesIO()
        Image.fromarray(st.session_state.final_result).save(buf_jpg, format='JPEG', quality=95)
        st.download_button(
            label="📥 Download JPEG",
            data=buf_jpg.getvalue(),
            file_name="logo_replacement_result.jpg",
            mime="image/jpeg",
            use_column_width=True
        )
    
    with col3:
        # Restart button
        if st.button("🔄 Start New"):
            # Clear session state
            for key in ['original_image', 'selected_area', 'final_result', 'current_step']:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()
    
    # Additional options
    st.subheader("🔄 Try Other Logos")
    
    if st.session_state.original_image and st.session_state.selected_area:
        # Quick logo switcher
        logo_files = []
        if os.path.exists("logos"):
            logo_files = [f for f in os.listdir("logos") if f.endswith('.png')]
        
        if logo_files:
            cols = st.columns(min(4, len(logo_files)))
            
            for idx, logo_file in enumerate(logo_files[:4]):
                with cols[idx]:
                    logo_path = f"logos/{logo_file}"
                    if os.path.exists(logo_path):
                        logo_img = Image.open(logo_path)
                        st.image(logo_img, caption=logo_file.replace('.png', ''), width=100)
                        
                        if st.button(f"Try {logo_file}", key=f"try_{idx}"):
                            result = replace_logo_clean(
                                st.session_state.original_image,
                                st.session_state.selected_area,
                                logo_path,
                                True
                            )
                            st.session_state.final_result = result
                            st.rerun()

# ==================== FOOTER ====================
st.sidebar.divider()
st.sidebar.title("📁 Project Structure")
st.sidebar.write("""
**logos/** - Brand logos (PNG)
**images/** - Sample images
**config/** - Settings files
**main_app.py** - Main application
""")

st.sidebar.title("✅ Features")
st.sidebar.write("""
- 📤 Image upload
- 🎯 Manual area selection  
- 🔄 Logo replacement
- 🌍 Location detection
- 📥 Multiple download formats
- 🖼️ Transparent PNG support
""")

# ==================== RUN APP ====================
if __name__ == "__main__":
    # Create necessary folders
    folders = ["logos", "images", "outputs", "config"]
    for folder in folders:
        if not os.path.exists(folder):
            os.makedirs(folder)
            st.sidebar.info(f"Created: {folder}/")
    
    # Check for logos
    if os.path.exists("logos"):
        logo_count = len([f for f in os.listdir("logos") if f.endswith('.png')])
        if logo_count == 0:
            st.warning("No logos found in 'logos/' folder")
            st.info("Please add brand logos as PNG files to the 'logos' folder")