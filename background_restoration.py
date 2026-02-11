import streamlit as st
import cv2
import numpy as np
from PIL import Image, ImageDraw
import io
import os
from ultralytics import YOLO
import requests  # NEW: Location detection ke liye

# Page setup
st.set_page_config(page_title="Background Restoration", layout="wide")
st.title("🎯 Logo Replacement with Background Restoration")
st.write("Remove old logo → Restore background → Place new logo naturally")

# NEW: Location detection functions
def get_user_country():
    """User ka country detect karta hai IP address se"""
    try:
        response = requests.get('https://ipinfo.io')
        data = response.json()
        country_code = data.get('country', 'US')
        return country_code
    except:
        return 'US'

def get_suggested_logo(country_code):
    """Country code se suggested logo batata hai"""
    country_logos = {
        "PK": "Pepsi",      # Pakistan
        "AE": "Fanta",      # UAE
        "GB": "Sprite",     # UK
        "IN": "Thumbs Up",  # India
        "US": "Coca Cola",  # USA
        "default": "Pepsi"
    }
    return country_logos.get(country_code, country_logos["default"])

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

def create_mask_from_bbox(image_shape, bbox):
    """Create binary mask from bounding box"""
    mask = np.zeros(image_shape[:2], dtype=np.uint8)
    x1, y1, x2, y2 = bbox
    mask[y1:y2, x1:x2] = 1
    return mask

def remove_logo_with_background_restoration(original_image, mask):
    """
    Remove logo and restore background using advanced techniques
    """
    original_np = np.array(original_image)
    
    # METHOD 1: Content-Aware Fill (OpenCV Inpainting)
    try:
        # Dilate mask to cover logo edges completely
        kernel = np.ones((3, 3), np.uint8)
        mask_dilated = cv2.dilate(mask, kernel, iterations=2)
        
        # Use OpenCV inpainting to restore background
        restored = cv2.inpaint(original_np, mask_dilated, inpaintRadius=3, flags=cv2.INPAINT_TELEA)
        
        st.success("✅ Used Content-Aware Fill (Inpainting)")
        return restored
        
    except Exception as e:
        st.warning("⚠️ Inpainting failed, using smart background sampling")
        return remove_logo_with_smart_sampling(original_np, mask)

def remove_logo_with_smart_sampling(original_np, mask):
    """
    Smart background sampling from surrounding areas
    """
    # Create a slightly larger mask for sampling
    kernel = np.ones((5, 5), np.uint8)
    mask_large = cv2.dilate(mask, kernel, iterations=3)
    
    # Get the area around the mask (background region)
    background_mask = mask_large - mask
    background_area = original_np * background_mask[:, :, np.newaxis]
    
    # Calculate average background color from surrounding area
    bg_pixels = background_area[np.where(background_mask > 0)]
    if len(bg_pixels) > 0:
        avg_color = np.median(bg_pixels, axis=0).astype(np.uint8)
    else:
        avg_color = [255, 255, 255]  # Fallback to white
    
    # Fill logo area with sampled background color/texture
    result = original_np.copy()
    
    # Simple color fill (you can enhance this with texture synthesis)
    result[mask > 0] = avg_color
    
    # Add some noise to make it look more natural
    noise_mask = mask > 0
    noise = np.random.randint(-10, 10, result[noise_mask].shape, dtype=np.int16)
    result[noise_mask] = np.clip(result[noise_mask].astype(np.int16) + noise, 0, 255).astype(np.uint8)
    
    return result

def advanced_logo_placement(cleaned_background, logo_image, mask, blend_strength=0.9):
    """
    Advanced logo placement with natural blending
    """
    background_np = cleaned_background
    logo_np = np.array(logo_image)
    
    # Get the region coordinates from mask
    coords = np.argwhere(mask)
    if len(coords) == 0:
        return background_np
    
    y1, x1 = coords.min(axis=0)
    y2, x2 = coords.max(axis=0)
    
    region_width = x2 - x1
    region_height = y2 - y1
    
    # Resize logo to fit the region (80% of region size)
    logo_width = int(region_width * 0.8)
    logo_height = int(region_height * 0.8)
    
    # Maintain aspect ratio
    logo_aspect = logo_np.shape[1] / logo_np.shape[0]
    region_aspect = region_width / region_height
    
    if logo_aspect > region_aspect:
        # Logo is wider
        new_width = logo_width
        new_height = int(logo_width / logo_aspect)
    else:
        # Logo is taller
        new_height = logo_height
        new_width = int(logo_height * logo_aspect)
    
    # Resize logo
    logo_resized = cv2.resize(logo_np, (new_width, new_height))
    
    # Calculate center position
    x_center = x1 + (region_width - new_width) // 2
    y_center = y1 + (region_height - new_height) // 2
    
    # Handle different logo formats
    if logo_resized.shape[2] == 4:  # RGBA with transparency
        return blend_logo_with_alpha(background_np, logo_resized, x_center, y_center, blend_strength)
    else:  # RGB without transparency
        return blend_logo_without_alpha(background_np, logo_resized, x_center, y_center, blend_strength)

def blend_logo_with_alpha(background, logo_rgba, x, y, blend_strength):
    """
    Blend RGBA logo with background using alpha channel
    """
    result = background.copy()
    logo_rgb = logo_rgba[:, :, :3]
    alpha = logo_rgba[:, :, 3] / 255.0 * blend_strength  # Apply blend strength
    
    h, w = logo_rgb.shape[:2]
    
    # Extract target region
    y1, y2 = max(0, y), min(background.shape[0], y + h)
    x1, x2 = max(0, x), min(background.shape[1], x + w)
    
    # Adjust logo if it goes out of bounds
    logo_h = y2 - y1
    logo_w = x2 - x1
    
    if logo_h != h or logo_w != w:
        logo_rgb = cv2.resize(logo_rgb, (logo_w, logo_h))
        alpha = cv2.resize(alpha, (logo_w, logo_h))
    
    # Alpha blending
    target_region = result[y1:y2, x1:x2]
    for c in range(3):
        target_region[:, :, c] = (
            target_region[:, :, c] * (1 - alpha) + 
            logo_rgb[:, :, c] * alpha
        )
    
    result[y1:y2, x1:x2] = target_region
    return result

def blend_logo_without_alpha(background, logo_rgb, x, y, blend_strength):
    """
    Blend RGB logo with background (no transparency)
    """
    result = background.copy()
    h, w = logo_rgb.shape[:2]
    
    # Create soft edges for natural blending
    soft_mask = create_soft_mask((h, w))
    alpha = soft_mask * blend_strength
    
    # Extract target region
    y1, y2 = max(0, y), min(background.shape[0], y + h)
    x1, x2 = max(0, x), min(background.shape[1], x + w)
    
    # Adjust logo if it goes out of bounds
    logo_h = y2 - y1
    logo_w = x2 - x1
    
    if logo_h != h or logo_w != w:
        logo_rgb = cv2.resize(logo_rgb, (logo_w, logo_h))
        alpha = cv2.resize(alpha, (logo_w, logo_h))
    
    # Alpha blending with soft edges
    target_region = result[y1:y2, x1:x2]
    for c in range(3):
        target_region[:, :, c] = (
            target_region[:, :, c] * (1 - alpha) + 
            logo_rgb[:, :, c] * alpha
        )
    
    result[y1:y2, x1:x2] = target_region
    return result

def create_soft_mask(size, feather_amount=20):
    """
    Create a soft-edged mask for natural blending
    """
    h, w = size
    mask = np.ones((h, w), dtype=np.float32)
    
    # Create feathered edges
    for i in range(feather_amount):
        mask[i, :] *= i / feather_amount  # Top edge
        mask[-(i+1), :] *= i / feather_amount  # Bottom edge
        mask[:, i] *= i / feather_amount  # Left edge
        mask[:, -(i+1)] *= i / feather_amount  # Right edge
    
    return mask

def main():
    # NEW: Location detection at start
    st.sidebar.header("📍 Location-Based Suggestions")
    with st.sidebar:
        if st.button("Detect My Location & Suggest Logo"):
            user_country = get_user_country()
            suggested_logo = get_suggested_logo(user_country)
            
            st.success(f"Detected Country: {user_country}")
            st.info(f"Suggested Brand: {suggested_logo}")
            st.write("💡 Upload this brand's logo for best results!")
    
    model = load_model()
    
    st.header("📸 Step 1: Upload Fridge Image")
    uploaded_file = st.file_uploader("Choose image...", type=['jpg', 'jpeg', 'png'])
    
    if uploaded_file:
        image = Image.open(uploaded_file)
        image_np = np.array(image)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Original Image")
            st.image(image, use_column_width=True)
            st.write(f"Image size: {image.size}")
        
        with col2:
            st.subheader("🔧 Logo Area Selection")
            
            st.write("### 🎯 Select Existing Logo Area")
            st.info("Draw rectangle around the logo you want to replace")
            
            col_a, col_b = st.columns(2)
            with col_a:
                x = st.slider("Left", 0, image_np.shape[1], 100)
                y = st.slider("Top", 0, image_np.shape[0], 100)
            with col_b:
                w = st.slider("Width", 10, image_np.shape[1], 150)
                h = st.slider("Height", 10, image_np.shape[0], 100)
            
            selected_bbox = [x, y, x+w, y+h]
            
            # Show selected area
            display_img = image_np.copy()
            cv2.rectangle(display_img, (x, y), (x+w, y+h), (255, 0, 0), 2)
            cv2.putText(display_img, "LOGO TO REPLACE", (x, y-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
            st.image(display_img, caption="Selected Logo Area", use_column_width=True)
            
            # Create mask
            mask = create_mask_from_bbox(image_np.shape, selected_bbox)
            
            # Blending settings
            st.subheader("🎚️ Blending Settings")
            blend_strength = st.slider("Logo Opacity", 0.5, 1.0, 0.9, 0.05,
                                     help="Higher = more opaque logo")
            
            st.subheader("🎨 Step 2: Upload New Logo")
            st.info("💡 Check sidebar for location-based suggestions!")
            logo_file = st.file_uploader("Choose new logo...", type=['png', 'jpg', 'jpeg'])
            
            if logo_file:
                logo_img = Image.open(logo_file)
                
                st.write("### 🔄 Processing Pipeline")
                col_proc1, col_proc2 = st.columns(2)
                
                with col_proc1:
                    st.image(logo_img, caption="New Logo", use_column_width=True)
                    
                    # Show processing steps
                    with st.spinner("Restoring background..."):
                        # Step 1: Remove old logo and restore background
                        cleaned_bg = remove_logo_with_background_restoration(image, mask)
                    
                    st.image(cleaned_bg, caption="1. Background Restored", use_column_width=True)
                
                with col_proc2:
                    with st.spinner("Placing new logo..."):
                        # Step 2: Place new logo with blending
                        final_image = advanced_logo_placement(cleaned_bg, logo_img, mask, blend_strength)
                    
                    st.image(final_image, caption="2. Final Result", use_column_width=True)
                    
                    # Process summary
                    st.success("""
                    **✅ PROCESS COMPLETE:**
                    - 🧹 Old logo removed
                    - 🎨 Background restored  
                    - 🖼️ New logo blended naturally
                    """)
                
                # Comparison
                st.subheader("📊 Before & After Comparison")
                comp_col1, comp_col2, comp_col3 = st.columns(3)
                
                with comp_col1:
                    st.image(image, caption="BEFORE", use_column_width=True)
                with comp_col2:
                    st.image(cleaned_bg, caption="BACKGROUND RESTORED", use_column_width=True)
                with comp_col3:
                    st.image(final_image, caption="AFTER", use_column_width=True)
                
                # Download
                buf = io.BytesIO()
                final_pil = Image.fromarray(final_image)
                final_pil.save(buf, format='PNG')
                
                st.download_button(
                    "📥 Download Final Image", 
                    buf.getvalue(), 
                    "natural_logo_replacement.png",
                    "image/png"
                )
                
                st.balloons()
                st.success("🎉 Natural Logo Replacement Complete!")

# Sidebar - UPDATED
st.sidebar.title("🎯 How It Works")
st.sidebar.write("""
**ADVANCED PROCESS:**
1. **📍 Detect Location** - Get user's country
2. **💡 Suggest Logo** - Recommend brand based on location  
3. **Select Logo Area** - Choose region to replace
4. **Background Restoration** - Remove old logo
5. **Natural Blending** - Place new logo
""")

st.sidebar.title("🔧 Techniques Used")
st.sidebar.write("""
- **IP Geolocation** - Detect user's country
- **OpenCV Inpainting** - Content-aware background fill
- **Alpha Blending** - Natural logo integration
- **Smart Suggestions** - Location-based brand mapping
""")

if __name__ == "__main__":
    main()