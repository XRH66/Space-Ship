import cv2
img = cv2.imread(r'X:\General-Project\Space-Ship\ref\views\contour_check.png')
crop = img[440:710, 50:910]
crop = cv2.resize(crop, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_NEAREST)
p = r'X:\General-Project\Space-Ship\ref\views\contour_check_side.png'
cv2.imwrite(p, crop)
crop2 = img[40:390, 50:910]
crop2 = cv2.resize(crop2, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_NEAREST)
p2 = r'X:\General-Project\Space-Ship\ref\views\contour_check_top.png'
cv2.imwrite(p2, crop2)
print('ok')