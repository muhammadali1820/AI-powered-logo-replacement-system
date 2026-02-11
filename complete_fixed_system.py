import streamlit as st
import cv2
import numpy as np
from PIL import Image
import requests
import json
import os
import io
# IP TESTING DATABASE - 
IP_TEST_DATABASE = {
    "🇵🇰 Pakistan (Mountain Dew)": "39.44.12.1",
    "🇺🇸 USA (Coca Cola)": "8.8.8.8", 
    "🇦🇪 UAE (Fanta)": "94.203.112.1",
    "🇬🇧 UK (Sprite)": "86.150.65.221"
}

def test_ip_location(ip_address):
    """IP address se country detect karta hai - Testing ke liye"""
    try:
        response = requests.get(f'https://ipinfo.io/{ip_address}/json', timeout=10)
        data = response.json()
        return data.get('country', 'Unknown')
    except Exception as e:
        return f"Error: {e}"

def ip_testing_system():
    """IP Testing Interface - Naya feature"""
    st.header("🔧 IP Testing Panel")
    st.write("Test different countries using real IP addresses")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📍 Select IP to Test")
        selected_ip_name = st.selectbox(
            "Choose IP Address:",
            options=list(IP_TEST_DATABASE.keys())
        )
        
        ip_address = IP_TEST_DATABASE[selected_ip_name]
        
        if st.button("🚀 Test This IP", type="primary"):
            with st.spinner(f"Testing {selected_ip_name}..."):
                # Detect country
                detected_country = test_ip_location(ip_address)
                
                # Show results
                st.success("✅ Detection Complete!")
                
                # Results in columns
                res_col1, res_col2, res_col3 = st.columns(3)
                
                with res_col1:
                    st.info(f"**IP Address:**\n`{ip_address}`")
                
                with res_col2:
                    st.success(f"**Detected Country:**\n`{detected_country}`")
                
                with res_col3:
                    logo_file = get_logo_for_country(detected_country) if len(detected_country) == 2 else "Unknown"
                    logo_exists = os.path.exists(logo_file) if len(detected_country) == 2 else False
                    status = "✅ Available" if logo_exists else "❌ Missing"
                    st.warning(f"**Logo:**\n`{logo_file}`\n{status}")
    
    with col2:
        st.subheader("📊 Available IPs")
        for ip_name, ip_addr in IP_TEST_DATABASE.items():
            st.write(f"- {ip_name}")
            st.write(f"  `{ip_addr}`")

# Check if fixed mask exists
def check_fixed_mask():
    return os.path.exists("fixed_mask_data.json")

def load_fixed_mask():
    try:
        with open("fixed_mask_data.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return None

# IMPROVED Location detection with multiple services
def get_user_country():
    """Auto detect with multiple services"""
    services = [
        'https://ipapi.co/json/',
        'http://ip-api.com/json/',
        'https://ipinfo.io/json'
    ]
    
    for service in services:
        try:
            response = requests.get(service, timeout=3)
            data = response.json()
            
            if 'ipapi.co' in service:
                country = data.get('country_code', None)
            elif 'ip-api.com' in service:
                country = data.get('countryCode', None)
            elif 'ipinfo.io' in service:
                country = data.get('country', None)
            
            if country and len(country) == 2:  # Valid country code
                return country
                
        except:
            continue
    
    return None  # Auto detect fail

def get_logo_for_country(country_code):
    """Sirf 4 countries ke liye 4 unique logos"""
    
    # 4 Countries = 4 Logos (1-1 mapping)
    logo_mapping = {
        "US": "coca_cola",    # USA → Coca Cola
        "PK": "dew",          # Pakistan → Mountain Dew  
        "AE": "fanta",        # UAE → Fanta
        "GB": "sprite"        # UK → Sprite
    }
    
    logo_name = logo_mapping.get(country_code, "coca_cola")  # Default Coca Cola
    return f"logos/{logo_name}.png"

# Logo replacement functions
def remove_logo_and_restore_background(original_image, mask_data):
    original_np = np.array(original_image)
    
    # Create mask from fixed coordinates
    mask = np.zeros(original_np.shape[:2], dtype=np.uint8)
    x, y, w, h = mask_data["x"], mask_data["y"], mask_data["width"], mask_data["height"]
    mask[y:y+h, x:x+w] = 255
    
    # Background restoration
    try:
        kernel = np.ones((3, 3), np.uint8)
        mask_dilated = cv2.dilate(mask, kernel, iterations=2)
        restored = cv2.inpaint(original_np, mask_dilated, inpaintRadius=3, flags=cv2.INPAINT_TELEA)
        return restored
    except:
        # Fallback
        result = original_np.copy()
        result[y:y+h, x:x+w] = [255, 255, 255]
        return result

def place_logo_automatically(cleaned_background, logo_path, mask_data):
    background_np = cleaned_background
    
    if not os.path.exists(logo_path):
        return background_np
    
    logo_img = Image.open(logo_path)
    logo_np = np.array(logo_img)
    
    # Use fixed coordinates
    x, y, w, h = mask_data["x"], mask_data["y"], mask_data["width"], mask_data["height"]
    
    # Logo resize
    logo_width = int(w * 0.8)
    logo_height = int(logo_width * (logo_np.shape[0] / logo_np.shape[1]))
    logo_resized = cv2.resize(logo_np, (logo_width, logo_height))
    
    # Center position
    x_center = x + (w - logo_width) // 2
    y_center = y + (h - logo_height) // 2
    
    # Place logo
    result = background_np.copy()
    
    if logo_resized.shape[2] == 4:  # RGBA
        logo_rgb = logo_resized[:, :, :3]
        alpha = logo_resized[:, :, 3] / 255.0
        
        target_area = result[y_center:y_center+logo_height, x_center:x_center+logo_width]
        for c in range(3):
            target_area[:, :, c] = (target_area[:, :, c] * (1 - alpha) + 
                                   logo_rgb[:, :, c] * alpha)
        result[y_center:y_center+logo_height, x_center:x_center+logo_width] = target_area
    else:
        result[y_center:y_center+logo_height, x_center:x_center+logo_width] = logo_resized
    
    return result

def setup_fixed_mask():
    st.header("🎯 Step 1: One-Time Fixed Mask Setup")
    
    uploaded_file = st.file_uploader("Upload fridge image for fixed mask...", type=['jpg', 'png', 'jpeg'])
    
    if uploaded_file:
        image = Image.open(uploaded_file)
        image_np = np.array(image)
        
        st.info("Select the EXACT area where logo should always be replaced")
        
        # Manual area selection
        col1, col2 = st.columns(2)
        with col1:
            x = st.slider("Left", 0, image_np.shape[1], 100)
            y = st.slider("Top", 0, image_np.shape[0], 100)
        with col2:
            w = st.slider("Width", 50, image_np.shape[1], 200)
            h = st.slider("Height", 50, image_np.shape[0], 150)
        
        selected_bbox = [x, y, x+w, y+h]
        
        # Show selected area
        display_img = image_np.copy()
        cv2.rectangle(display_img, (x, y), (x+w, y+h), (0, 255, 0), 3)
        cv2.putText(display_img, "FIXED AREA", (x, y-10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        st.image(display_img, caption="Fixed Logo Area", use_column_width=True)
        
        # Save fixed mask
        if st.button("💾 Save Fixed Mask"):
            # Save base image
            image.save("images/fridge_base.png")
            
            # Save mask data
            mask_data = {
                "x": x, "y": y, "width": w, "height": h,
                "image_path": "images/fridge_base.png"
            }
            
            with open("fixed_mask_data.json", "w") as f:
                json.dump(mask_data, f)
            
            st.success("✅ Fixed mask saved! Now refresh the page.")
            st.stop()

def automatic_system():
    st.header("🌍 Step 2: Automatic Location Detection")
    
    # Load fixed mask
    mask_data = load_fixed_mask()
    
    if not mask_data:
        st.error("❌ Fixed mask not found! Please set up fixed mask first.")
        return
    
    st.success("✅ Fixed mask loaded!")
    
    # IMPROVED: Auto detect with fallback
    auto_country = get_user_country()
    
    if auto_country:
        st.success(f"📍 Auto Detected Country: {auto_country}")
        selected_country = auto_country
    else:
        st.warning("❌ Auto detection failed (Network issue)")
        st.info("Please select country manually:")
                # Country options - Sirf 4
        country_options = {
            "🇺🇸 USA": "US",
            "🇵🇰 Pakistan": "PK", 
            "🇦🇪 UAE": "AE",
            "🇬🇧 UK": "GB"
        }
        
        selected_country_name = st.selectbox(
            "Select Country:",
            options=list(country_options.keys())
        )
        selected_country = country_options[selected_country_name]
    
    # Get logo for country
    logo_path = get_logo_for_country(selected_country)
    logo_name = os.path.basename(logo_path).replace('.png', '').replace('_', ' ').title()
    
    st.info(f"**{selected_country}** → **{logo_name}**")
    
    # Load base image
    base_image_path = mask_data["image_path"]
    
    if os.path.exists(base_image_path):
        fridge_image = Image.open(base_image_path)
        
        # Show fixed area
        display_img = np.array(fridge_image.copy())
        x, y, w, h = mask_data["x"], mask_data["y"], mask_data["width"], mask_data["height"]
        cv2.rectangle(display_img, (x, y), (x+w, y+h), (0, 255, 0), 2)
        
        col1, col2 = st.columns(2)
        with col1:
            st.image(display_img, caption="Fixed Area (Green Box)", use_column_width=True)
        
        if os.path.exists(logo_path):
            if st.button("🚀 Process Automatic Replacement"):
                with st.spinner("Processing automatically..."):
                    # Background restoration
                    cleaned_bg = remove_logo_and_restore_background(fridge_image, mask_data)
                    
                    # Logo placement
                    final_image = place_logo_automatically(cleaned_bg, logo_path, mask_data)
                
                with col2:
                    st.image(final_image, caption=f"Final - {selected_country}", use_column_width=True)
                
                st.success(f"🎉 {selected_country} gets {logo_name}!")
                
                # Download
                buf = io.BytesIO()
                Image.fromarray(final_image).save(buf, format='PNG')
                st.download_button(
                    "📥 Download", 
                    buf.getvalue(), 
                    f"auto_{selected_country}.png",
                    "image/png"
                )
        else:
            st.error(f"❌ Logo not found: {logo_path}")
    else:
        st.error("❌ Base image not found!")

def main():
    # Check if fixed mask exists
    has_fixed_mask = check_fixed_mask()
    
    # Navigation sidebar
    st.sidebar.title("🎯 Navigation")
    app_mode = st.sidebar.radio("Choose Mode:", ["Logo Replacement", "IP Testing"])
    
    if app_mode == "Logo Replacement":
        if not has_fixed_mask:
            st.warning("🔧 Fixed Mask Not Setup Yet")
            setup_fixed_mask()
        else:
            st.success("✅ Fixed Mask Ready!")
            automatic_system()
    else:
        ip_testing_system()

if __name__ == "__main__":
    main()