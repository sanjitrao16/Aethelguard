import cv2
import numpy as np

# Load both images
original = cv2.imread('storage/images/stock-image-2.jpg')
watermarked = cv2.imread('storage/issued_copies/issued_TRK-PIPELINE-2026.png')

# Calculate the absolute difference
diff = cv2.absdiff(original, watermarked)

# Amplify the difference so we can see it (multiply by 50)
amplified_diff = diff * 50

# Save the ghost image
cv2.imwrite('watermark_footprint_another.png', amplified_diff)
print("Look at watermark_footprint.png to see exactly where the data is hidden.")