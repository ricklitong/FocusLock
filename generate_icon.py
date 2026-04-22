import os
import sys

try:
    from PIL import Image, ImageDraw
except ImportError:
    print("Pillow not installed, attempting to install...")
    os.system(f"{sys.executable} -m pip install Pillow")
    from PIL import Image, ImageDraw

def create_lock_icon(size, filename):
    # Create a new image with a transparent background
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Calculate coordinates relative to size
    color = '#00d9a3'
    
    # Dimensions for 256x256
    # Body: 64 to 192 (width 128), 112 to 208 (height 96)
    # Shackle: circle from 80 to 176, top at 48, bottom at 144. Width 96, height 96
    
    scale = size / 256.0
    
    body_x0 = 56 * scale
    body_y0 = 112 * scale
    body_x1 = 200 * scale
    body_y1 = 216 * scale
    body_r = 16 * scale
    
    shackle_x0 = 80 * scale
    shackle_y0 = 40 * scale
    shackle_x1 = 176 * scale
    shackle_y1 = 136 * scale
    shackle_w = 20 * scale

    # Draw shackle
    draw.arc([shackle_x0, shackle_y0, shackle_x1, shackle_y1], 180, 0, fill=color, width=int(shackle_w))
    # Extend shackle down into the body
    draw.line([shackle_x0 + shackle_w/2, shackle_y0 + (shackle_y1-shackle_y0)/2, 
               shackle_x0 + shackle_w/2, body_y0 + 10*scale], fill=color, width=int(shackle_w))
    draw.line([shackle_x1 - shackle_w/2, shackle_y0 + (shackle_y1-shackle_y0)/2, 
               shackle_x1 - shackle_w/2, body_y0 + 10*scale], fill=color, width=int(shackle_w))

    # Draw body (rounded rectangle)
    draw.rounded_rectangle([body_x0, body_y0, body_x1, body_y1], radius=body_r, fill=color)

    # Draw keyhole
    keyhole_bg = (0, 0, 0, 0) # Transparent to cut out, or dark color. Since we can't easily cut out, let's use dark grey or white.
    # We will just draw the keyhole in transparent by using an ImageDraw with transparency? No, Pillow doesn't do "erase" easily.
    # So let's draw it in #1a1a1a (dark grey) to simulate a cutout if we add a dark background. Wait, if it's transparent bg, we should use a composite or just a dark color.
    keyhole_color = '#1e1e1e' # dark grey
    
    center_x = size / 2
    kh_circle_y = 144 * scale
    kh_circle_r = 12 * scale
    
    draw.ellipse([center_x - kh_circle_r, kh_circle_y - kh_circle_r, 
                  center_x + kh_circle_r, kh_circle_y + kh_circle_r], fill=keyhole_color)
    
    kh_base_w = 16 * scale
    kh_base_y = 184 * scale
    
    draw.polygon([
        (center_x - kh_circle_r*0.6, kh_circle_y),
        (center_x + kh_circle_r*0.6, kh_circle_y),
        (center_x + kh_base_w/2, kh_base_y),
        (center_x - kh_base_w/2, kh_base_y)
    ], fill=keyhole_color)

    # To make it truly transparent cutout, let's convert pixels
    pixels = img.load()
    dark_grey = (30, 30, 30, 255)
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = pixels[x, y]
            if r == 30 and g == 30 and b == 30: # 1e1e1e
                pixels[x, y] = (0, 0, 0, 0)

    # Ensure assets dir exists
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    img.save(filename)
    print(f"Saved {filename}")

if __name__ == '__main__':
    base_dir = r"D:\code\AIGC\oneScreenFocus\assets"
    create_lock_icon(256, os.path.join(base_dir, "icon.png"))
    create_lock_icon(16, os.path.join(base_dir, "icon_16.png"))
    create_lock_icon(32, os.path.join(base_dir, "icon_32.png"))
    create_lock_icon(48, os.path.join(base_dir, "icon_48.png"))
