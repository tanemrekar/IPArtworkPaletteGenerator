import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk
import cv2
import numpy as np
from collections import Counter

class ArtworkPaletteGenerator:
    def __init__(self, root):
        self.root = root
        # Title
        self.root.title("Artwork Palette Generator")
        self.root.geometry("1150x700")
        self.root.configure(bg="#2c3e50")

        # Frontend
        
        # Header
        header_frame = tk.Frame(root, bg="#34495e", pady=15)
        header_frame.pack(fill=tk.X)
        
        # Title
        title_lbl = tk.Label(header_frame, text="Artwork Palette Generator", 
                             font=("Segoe UI", 24, "bold"), bg="#34495e", fg="#ecf0f1")
        title_lbl.pack()
        
        # Control Panel
        control_frame = tk.Frame(root, bg="#2c3e50", pady=20)
        control_frame.pack()

        self.btn_upload = tk.Button(control_frame, text="Upload Image", command=self.upload_image,
                                    font=("Segoe UI", 12), bg="#3498db", fg="white", 
                                    activebackground="#2980b9", activeforeground="white", 
                                    padx=20, pady=10, relief="flat", borderwidth=0)
        self.btn_upload.pack(side=tk.LEFT, padx=10)

        self.btn_save = tk.Button(control_frame, text="Save Report", command=self.save_report,
                                  font=("Segoe UI", 12), bg="#27ae60", fg="white", 
                                  activebackground="#219150", activeforeground="white",
                                  padx=20, pady=10, relief="flat", borderwidth=0, state=tk.DISABLED)
        self.btn_save.pack(side=tk.LEFT, padx=10)

        # Main Content Area
        content_frame = tk.Frame(root, bg="#2c3e50")
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Input Artwork
        self.left_frame = tk.LabelFrame(content_frame, text="Original Artwork", 
                                        font=("Segoe UI", 12, "bold"), bg="#2c3e50", fg="white", bd=2)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
        
        self.lbl_image = tk.Label(self.left_frame, text="No image selected", bg="#34495e", fg="#95a5a6")
        self.lbl_image.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Output Palette
        self.right_frame = tk.LabelFrame(content_frame, text="Dominant Color Palette (Max 7 Tones)", 
                                         font=("Segoe UI", 12, "bold"), bg="#2c3e50", fg="white", bd=2)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10)

        # Scrollbar
        self.canvas = tk.Canvas(self.right_frame, bg="#2c3e50", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.right_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#2c3e50")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Variables
        self.image_path = None
        self.palette_data = [] 

    def upload_image(self):
        path = filedialog.askopenfilename(filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp")])
        if path:
            self.image_path = path
            self.display_image(path)
            self.process_image(path)
            self.btn_save.config(state=tk.NORMAL)

    def display_image(self, path):
        img = Image.open(path)
        img.thumbnail((500, 500))
        self.tk_img = ImageTk.PhotoImage(img)
        self.lbl_image.config(image=self.tk_img, text="")

    def process_image(self, path):
        # Clear previous results
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.palette_data = []
        
        # Loading feedback
        loading_lbl = tk.Label(self.scrollable_frame, text="Processing image...", bg="#2c3e50", fg="white", font=("Segoe UI", 12))
        loading_lbl.pack(pady=20)
        self.root.update()

        # Backend
        
        # 1. Image Read
        image = cv2.imread(path)
        if image is None: return
        
        h, w = image.shape[:2]
        if w > 400:
            scale = 400 / w
            image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

        # Filtering
        image_blur = cv2.medianBlur(image, 9)

        # RGB to HSV Color Space Conversion 
        image_hsv = cv2.cvtColor(image_blur, cv2.COLOR_BGR2HSV)

        # Segmentation and Grouping
        image_filtered = cv2.pyrMeanShiftFiltering(image_hsv, sp=40, sr=80)

        # Quantization
        quantization = 24
        pixels = image_filtered.reshape((-1, 3))
        pixels = (pixels // quantization) * quantization + (quantization // 2)
        
        # Histogram Analysis
        pixels_tuple = [tuple(p) for p in pixels]
        counts = Counter(pixels_tuple)
        
        # Getting dominant colors
        total_pixels = len(pixels)
        sorted_colors = counts.most_common(10) 

        # Filtering
        valid_colors = []
        valid_counts = []
        
        for color_tuple, count in sorted_colors:
            ratio = count / total_pixels
            if ratio >= 0.01: # Threshold to ignore < 1% noise
                valid_colors.append(color_tuple)
                valid_counts.append(count)
            # Limiting to 7 colors
            if len(valid_colors) >= 7: 
                break
        
        # Normalization
        filtered_total = sum(valid_counts)

        loading_lbl.destroy() 

        for i, color_hsv_tuple in enumerate(valid_colors):
            count = valid_counts[i]
            
            # Recalculate ratio
            ratio = count / filtered_total if filtered_total > 0 else 0
            
            # HSV back to RGB
            color_hsv_np = np.array([[color_hsv_tuple]], dtype="uint8")
            color_rgb = cv2.cvtColor(color_hsv_np, cv2.COLOR_HSV2RGB)[0][0]
            
            r, g, b = int(color_rgb[0]), int(color_rgb[1]), int(color_rgb[2])
            hex_code = f"#{r:02x}{g:02x}{b:02x}"
            percentage_str = f"{ratio*100:.2f}%"

            # Store data
            self.palette_data.append((hex_code, (r, g, b), percentage_str))

            # Add to Interface
            self.create_palette_row(hex_code, (r,g,b), percentage_str)

    def create_palette_row(self, hex_code, rgb, percentage):
        row_frame = tk.Frame(self.scrollable_frame, bg="#34495e", pady=5, padx=5)
        row_frame.pack(fill=tk.X, pady=5, padx=10)

        # Color Box
        color_box = tk.Label(row_frame, bg=hex_code, width=10, height=3, relief="raised")
        color_box.pack(side=tk.LEFT, padx=10)

        # Info Text
        info_text = f"HEX: {hex_code}\nRGB: {rgb}\nRatio: {percentage}"
        lbl_info = tk.Label(row_frame, text=info_text, font=("Consolas", 11), 
                            bg="#34495e", fg="white", justify=tk.LEFT)
        lbl_info.pack(side=tk.LEFT, padx=10)

    def save_report(self):
        # Save Palette Report
        if not self.palette_data: return
        
        file_path = filedialog.asksaveasfilename(defaultextension=".txt",
                                                 filetypes=[("Text File", "*.txt")])
        if file_path:
            try:
                with open(file_path, "w") as f:
                    f.write("ARTWORK PALETTE GENERATOR REPORT\n")
                    f.write("================================\n\n")
                    for hex_c, rgb, ratio in self.palette_data:
                        f.write(f"Color: {hex_c} | RGB: {rgb} | Ratio: {ratio}\n")
                messagebox.showinfo("Success", "Report saved successfully.")
            except Exception as e:
                messagebox.showerror("Error", f"Could not save report: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = ArtworkPaletteGenerator(root)
    root.mainloop()