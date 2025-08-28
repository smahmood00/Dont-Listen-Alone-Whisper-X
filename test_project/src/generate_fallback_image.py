import google.generativeai as genai
from PIL import Image
from io import BytesIO
import sys
from pathlib import Path

# Configure the API
genai.configure(api_key="AIzaSyCc69lZ8nKvjDrrfPaT0YTUKpWvBnJ0JEI")

def generate_fallback_image():
    """Generate a simple, calming historical fallback image"""
    
    # Create a simple prompt for a generic historical scene
    prompt = """
    Create a gentle, calming vintage-style illustration suitable as a fallback image for historical bedtime stories:
    
    A distant view of an old castle or manor house silhouetted against a peaceful twilight sky, with soft clouds and a warm glow from distant windows. The scene should be dreamy and non-specific, suitable for any historical period.
    
    STYLE REQUIREMENTS:
    - Vintage illustration style
    - Muted sepia tones
    - Soft, blurred edges
    - Dreamlike atmosphere
    - No detailed human figures
    - Gentle, calming mood
    - Suitable for bedtime viewing
    
    TECHNICAL REQUIREMENTS:
    - 16:9 aspect ratio
    - Balanced composition
    - Low contrast
    - Soft lighting
    """
    
    # Generate the image
    model = genai.GenerativeModel('gemini-2.0-flash-preview-image-generation')
    response = model.generate_content(
        prompt,
        generation_config=genai.GenerationConfig(
            temperature=0.4
        ),
        stream=False
    )
    
    # Extract and save the image
    for part in response.candidates[0].content.parts:
        if hasattr(part, 'inline_data') and part.inline_data is not None:
            image_bytes = part.inline_data.data
            image = Image.open(BytesIO(image_bytes))
            if image.mode != 'RGB':
                image = image.convert('RGB')
            return image
    
    return None

if __name__ == "__main__":
    # Generate and save the fallback image
    fallback_image = generate_fallback_image()
    if fallback_image:
        output_path = Path(__file__).parent.parent / "assets" / "fallback_image.jpg"
        fallback_image.save(output_path, quality=95, optimize=True)
        print(f"✅ Fallback image generated and saved to: {output_path}")
    else:
        print("❌ Failed to generate fallback image")
        sys.exit(1) 