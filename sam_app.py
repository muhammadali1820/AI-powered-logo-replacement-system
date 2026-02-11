import streamlit as st
import torch
import numpy as np
from PIL import Image
import cv2
import io
import os
from segment_anything import sam_model_registry, SamAutomaticMaskGenerator

# Page setup
st.set_page_config(page_title="Smart Logo Replacer", layout="wide")
st.title("🎯 Smart Logo Replacement")
st.write("Upload image → See numbered segments → Select area → Replace logo")

# Auto create folders
def create_folders():
    folders = ['models', 'images', 'logos', 'outputs']
    for folder in folders:
        if not os.path.exists(folder):
            os.makedirs(folder)
            st.sidebar.info(f"Created folder: {folder}")

create_folders()

# Load SAM model
@st.cache_resource
def load_sam_model():
    try:
        sam_checkpoint = "models/sam_vit_h_4b8939.pth"
        
        # Check if model exists
        if not os.path.exists(sam_checkpoint):
            st.error(f"❌ SAM model not found at: {sam_checkpoint}")
            st.info("""
            📥 Please download SAM model manually:
            1. Go to: https://dl.fbaipublicfiles.com/segment_anything/sam_vit_h_4b8939.pth
            2. Download the file (2.4GB)
            3. Save it in 'models' folder as 'sam_vit_h_4b8939.pth'
            """)
            return None
            
        model_type = "vit_h"
        device = "cuda" if torch.cuda.is_available() else "cpu"
        st.sidebar.info(f"Using device: {device}")
        
        sam = sam_model_registry[model_type](checkpoint=sam_checkpoint)
        sam.to(device=device)
        
        mask_generator = SamAutomaticMaskGenerator(
            model=sam,
            points_per_side=32,
            pred_iou_thresh=0.86,
            stability_score_thresh=0.92,
            min_mask_region_area=100,
        )
        st.success("✅ SAM Model loaded successfully!")
        return mask_generator
    except Exception as e:
        st.error(f"❌ SAM Model loading error: {e}")
        return None

def show_masks_with_numbers(image_np, masks):
    """Show masks with numbers like in article"""
    if len(masks) == 0:
        return image_np
    
    output_image = image_np.copy()
    sorted_masks = sorted(enumerate(masks), key=lambda x: x[1]['area'], reverse=True)
    
    for original_idx, ann in sorted_masks:
        mask = ann['segmentation']
        color = np.random.randint(50, 255, 3).tolist()
        
        colored_mask = np.zeros_like(output_image)
        colored_mask[mask] = color
        output_image = cv2.addWeighted(output_image, 0.7, colored_mask, 0.3, 0)
        
        contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            M = cv2.moments(contours[0])
            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
                cv2.putText(output_image, str(original_idx), (cx, cy), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 3)
    
    return output_image

def replace_logo_in_area(original_image, mask, new_logo):
    """Replace logo in selected mask area"""
    try:
        original_np = np.array(original_image)
        new_logo_np = np.array(new_logo)
        
        coords = np.argwhere(mask)
        if len(coords) == 0:
            return original_np
            
        y1, x1 = coords.min(axis=0)
        y2, x2 = coords.max(axis=0) + 1
        
        bbox_width = x2 - x1
        bbox_height = y2 - y1
        
        if new_logo_np.shape[2] == 4:  # RGBA
            logo_rgb = new_logo_np[:, :, :3]
            alpha = new_logo_np[:, :, 3] / 255.0
            
            scale_factor = 0.7
            logo_height = int(bbox_height * scale_factor)
            logo_width = int(bbox_width * scale_factor)
            
            logo_aspect = new_logo_np.shape[1] / new_logo_np.shape[0]
            if logo_aspect > 1:
                new_width = min(logo_width, bbox_width)
                new_height = int(new_width / logo_aspect)
            else:
                new_height = min(logo_height, bbox_height)
                new_width = int(new_height * logo_aspect)
            
            logo_resized = cv2.resize(logo_rgb, (new_width, new_height))
            alpha_resized = cv2.resize(alpha, (new_width, new_height))
            
            y_pos = y1 + (bbox_height - new_height) // 2
            x_pos = x1 + (bbox_width - new_width) // 2
            
            result_image = original_np.copy()
            target_area = result_image[y_pos:y_pos+new_height, x_pos:x_pos+new_width]
            
            for c in range(3):
                target_area[:, :, c] = (
                    target_area[:, :, c] * (1 - alpha_resized) + 
                    logo_resized[:, :, c] * alpha_resized
                )
            
            result_image[y_pos:y_pos+new_height, x_pos:x_pos+new_width] = target_area
            
        else:  # RGB
            logo_height = int(bbox_height * 0.7)
            logo_width = int(logo_height * (new_logo_np.shape[1] / new_logo_np.shape[0]))
            
            logo_resized = cv2.resize(new_logo_np, (logo_width, logo_height))
            
            y_pos = y1 + (bbox_height - logo_height) // 2
            x_pos = x1 + (bbox_width - logo_width) // 2
            
            result_image = original_np.copy()
            result_image[y_pos:y_pos+logo_height, x_pos:x_pos+logo_width] = logo_resized
        
        return result_image
        
    except Exception as e:
        st.error(f"Logo replacement error: {e}")
        return original_image

def main():
    # Load model
    mask_generator = load_sam_model()
    if mask_generator is None:
        return
    
    # File upload
    st.header("📸 Step 1: Upload Image")
    uploaded_file = st.file_uploader("Choose an image...", type=['jpg', 'jpeg', 'png'])
    
    if uploaded_file is not None:
        image = Image.open(uploaded_file)
        image_np = np.array(image)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Original Image")
            st.image(image, use_column_width=True)
        
        with col2:
            st.subheader("🔍 Step 2: Segmenting Image...")
            
            with st.spinner("Generating segments... This may take 10-30 seconds"):
                masks = mask_generator.generate(image_np)
            
            if masks and len(masks) > 0:
                st.success(f"✅ Found {len(masks)} segments!")
                
                segmented_image = show_masks_with_numbers(image_np, masks)
                st.subheader("🎨 Numbered Segments")
                st.image(segmented_image, use_column_width=True)
                st.info("💡 Each number represents a different area. Choose fridge door number!")
                
                st.subheader("📝 Step 3: Select Area")
                mask_index = st.number_input(
                    "Enter the NUMBER of fridge door area:",
                    min_value=0,
                    max_value=len(masks)-1,
                    value=0,
                    help="Choose the number from the image above"
                )
                
                selected_mask = masks[mask_index]['segmentation']
                mask_display = (selected_mask * 255).astype(np.uint8)
                st.image(mask_display, caption=f"Selected Area #{mask_index}", use_column_width=True)
                
                st.subheader("🔄 Step 4: Logo Replacement")
                logo_file = st.file_uploader("Upload new logo", type=['png', 'jpg', 'jpeg'])
                
                if logo_file:
                    new_logo = Image.open(logo_file)
                    
                    st.write("### Preview")
                    col_logo1, col_logo2 = st.columns(2)
                    
                    with col_logo1:
                        st.image(new_logo, caption="New Logo", use_column_width=True)
                    
                    with st.spinner("Placing logo..."):
                        final_image = replace_logo_in_area(image, selected_mask, new_logo)
                    
                    with col_logo2:
                        st.image(final_image, caption="Final Result", use_column_width=True)
                    
                    # Save to outputs folder
                    output_filename = f"outputs/result_{len(os.listdir('outputs'))+1}.png"
                    Image.fromarray(final_image).save(output_filename)
                    st.success(f"💾 Saved as: {output_filename}")
                    
                    buf = io.BytesIO()
                    Image.fromarray(final_image).save(buf, format='PNG')
                    buf.seek(0)
                    
                    st.download_button(
                        label="📥 Download Final Image",
                        data=buf,
                        file_name="fridge_with_logo.png",
                        mime="image/png"
                    )
                    
                    st.balloons()
                    st.success("🎉 Logo successfully replaced!")
            else:
                st.error("❌ No segments found! Try a different image.")

# Sidebar
st.sidebar.title("📁 Your Files")
st.sidebar.write("""
**images/** - fridge.jpg
**logos/** - coca-cola.png, dew.png, fanta.png, sprite.png
**outputs/** - Results will save here
""")

st.sidebar.title("🎯 How to Use")
st.sidebar.write("""
1. **Upload** fridge image
2. **Wait** for segments (10-30 sec)
3. **Choose number** of fridge door
4. **Upload** logo from logos folder
5. **Download** final image
""")

if __name__ == "__main__":
    main()