import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from PIL import Image, ImageTk, ImageGrab
import cv2
import numpy as np
import os
import re
import time
import keyboard  # keyboard kütüphanesini içe aktarın
import json  # JSON işlemleri için kütüphane


class ImageCropperApp:
    def __init__(self, master):
        self.master = master
        master.title("Resim Kırpma Aracı (Gelişmiş)")
        self.question_counter = 0
        self.image_paths = []
        self.current_image_index = -1
        self.original_image = None
        self.display_image = None
        self.photo_image = None

        self.temp_rect_id = None
        self.start_x = None
        self.start_y = None

        self.selected_regions = {
            "soru": [],
            "siklar": []
        }
        # Yeni: Seçilen her soru alanının doğru cevabını tutar.
        self.current_answers = {}
        self.all_answers = []

        # Yeni: Cevap anahtarı eklenecek mi?
        self.should_ask_for_answers = True

        self.current_selection_type = None
        self.history = []

        self.is_moving = False
        self.is_dragging_line = False
        self.dragged_line_info = None
        self.moving_rect_type = None
        self.move_offset_x = 0
        self.move_offset_y = 0

        self.canvas_rect_ids = {"soru": [], "siklar": []}
        self.canvas_line_ids = []
        self.image_display_coords = (0, 0, 0, 0)

        # --- Şablon Yönetimi ---
        self.TEMPLATE_FILE = "cropping_templates.json"
        self.templates = self.load_templates_from_file()
        self.is_template_recording = False
        self.current_template_name = ""
        self.template_patterns_to_record = []

        # Yeni: Uygulanacak şablon bilgisi
        self.template_to_apply = None
        self.template_application_mode = "none"  # "sequential", "repeating"
        self.repeating_template_count = 0
        self.applied_count = 0

        # --- Main Layout Frames ---
        self.main_frame = tk.Frame(master)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        # Arayüz Bileşenleri - Sol Bölge
        self.canvas = tk.Canvas(self.main_frame, bg="grey", cursor="cross")
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Arayüz Bileşenleri - Sağ Bölge (Butonlar)
        self.control_frame = tk.Frame(self.main_frame, width=200)
        self.control_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=5, pady=5)
        self.control_frame.pack_propagate(False)

        # Geri Dönüş ve Yükleme Butonu
        self.load_folder_button = tk.Button(self.control_frame, text="Resim Klasörü Yükle",
                                            command=self.load_image_folder)
        self.load_folder_button.pack(pady=5, fill=tk.X)

        self.screenshot_button = tk.Button(self.control_frame, text="Ekran Görüntüsü Al (Ctrl+S)",
                                           command=self.take_screenshot)
        self.screenshot_button.pack(pady=5, fill=tk.X)

        # --- Şablon Yönetimi Butonları ---
        self.template_frame = tk.LabelFrame(self.control_frame, text="Şablon Yönetimi")
        self.template_frame.pack(pady=10, fill=tk.X)

        self.btn_template_record = tk.Button(self.template_frame, text="Şablon Kaydını BAŞLAT/DURDUR (T)",
                                             command=self.toggle_template_recording)
        self.btn_template_record.pack(pady=2, fill=tk.X)

        self.btn_apply_template = tk.Button(self.template_frame, text="Kayıtlı Şablonu Uygula",
                                            command=self.prompt_template_application)
        self.btn_apply_template.pack(pady=2, fill=tk.X)

        # Soru Numarası Etiketi
        self.question_label = tk.Label(self.control_frame, text="Soru Numarası: -")
        self.question_label.pack(pady=(10, 5), fill=tk.X)

        # Yeni eklenen sayaç sıfırlama butonu
        self.reset_counter_button = tk.Button(self.control_frame, text="Soru Sayacını Sıfırla",
                                              command=self.reset_question_counter)
        self.reset_counter_button.pack(pady=5, fill=tk.X)

        # Seçim Butonları
        self.btn_soru = tk.Button(self.control_frame, text="Soru Alanı Seç (C)",
                                  command=lambda: self.set_selection_type("soru"))
        self.btn_soru.pack(pady=2, fill=tk.X)

        self.btn_siklar = tk.Button(self.control_frame, text="Şıklar Alanı Seç (X)",
                                    command=lambda: self.set_selection_type("siklar"), state=tk.DISABLED)
        self.btn_siklar.pack(pady=2, fill=tk.X)

        # Geri Al Butonu
        self.undo_button = tk.Button(self.control_frame, text="Son Seçimi Geri Al (Ctrl+Z)",
                                     command=lambda: self.undo_last_selection(None))
        self.undo_button.pack(pady=2, fill=tk.X)

        # Şık Düzeni Checkbox'ları
        self.layout_label = tk.Label(self.control_frame, text="Şık Düzeni:")
        self.layout_label.pack(pady=(10, 0), fill=tk.X)

        self.option_layout = tk.StringVar(value="")

        self.all_checkbox_frame = tk.Frame(self.control_frame)
        self.all_checkbox_frame.pack(pady=5, fill=tk.X)

        self.first_row_frame = tk.Frame(self.all_checkbox_frame)
        self.first_row_frame.pack(pady=2, fill=tk.X)
        self.chk_1x4 = tk.Checkbutton(self.first_row_frame, text="1x4", variable=self.option_layout, onvalue="1x4",
                                      offvalue="", command=self.update_layout)
        self.chk_1x4.pack(side=tk.LEFT, padx=2)
        self.chk_2x2 = tk.Checkbutton(self.first_row_frame, text="2x2", variable=self.option_layout, onvalue="2x2",
                                      offvalue="", command=self.update_layout)
        self.chk_2x2.pack(side=tk.LEFT, padx=2)
        self.chk_1x3 = tk.Checkbutton(self.first_row_frame, text="1x3", variable=self.option_layout, onvalue="1x3",
                                      offvalue="", command=self.update_layout)
        self.chk_1x3.pack(side=tk.LEFT, padx=2)
        self.second_row_frame = tk.Frame(self.all_checkbox_frame)
        self.second_row_frame.pack(pady=2, fill=tk.X)
        self.chk_3x1 = tk.Checkbutton(self.second_row_frame, text="3x1", variable=self.option_layout, onvalue="3x1",
                                      offvalue="", command=self.update_layout)
        self.chk_3x1.pack(side=tk.LEFT, padx=2)
        self.chk_4x1 = tk.Checkbutton(self.second_row_frame, text="4x1", variable=self.option_layout, onvalue="4x1",
                                      offvalue="", command=self.update_layout)
        self.chk_4x1.pack(side=tk.LEFT, padx=2)

        self.save_current_button = tk.Button(self.control_frame, text="Kırpmaları Kaydet (V)",
                                             command=lambda: self.save_current_crops(
                                                 load_next=True if self.image_paths else False))
        self.save_current_button.pack(pady=(15, 2), fill=tk.X)
        self.previous_image_button = tk.Button(self.control_frame, text="Önceki Resim",
                                               command=self.load_previous_image, state=tk.DISABLED)
        self.previous_image_button.pack(pady=2, fill=tk.X)
        self.next_image_button = tk.Button(self.control_frame, text="Sonraki Resim", command=self.load_next_image,
                                           state=tk.DISABLED)
        self.next_image_button.pack(pady=2, fill=tk.X)

        # Yeni Kapat Butonu
        self.close_button = tk.Button(self.control_frame, text="Uygulamayı Kapat (Esc)",
                                      command=self.master.destroy, bg="red", fg="white")
        self.close_button.pack(pady=(20, 5), fill=tk.X)

        self.status_label = tk.Label(master, text="Lütfen resim klasörü yükleyin.")
        self.status_label.pack(pady=5, fill=tk.X)

        # Hata alınan kısımların bind edilmesi (Metotlar aşağıda mevcut)
        self.canvas.bind("<ButtonPress-1>", self.on_button_press)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_button_release)

        # Klavye Kısayolları
        self.master.bind("<Control-z>", self.undo_last_selection)
        self.master.bind("<Command-z>", self.undo_last_selection)
        self.master.bind("c", lambda event: self.set_selection_type("soru"))
        self.master.bind("x", lambda event: self.set_selection_type("siklar"))
        self.master.bind("v", self.save_and_next_on_key)
        self.master.bind('t',
                         lambda event: self.toggle_template_recording())  # Yeni Kısayol: Şablon kaydını başlat/durdur
        self.master.bind('<Escape>', lambda event: self.master.destroy())
        self.canvas.bind("<Configure>", self.on_resize)

        # Uygulamayı tam ekran modunda başlatır
        self.master.attributes('-fullscreen', True)

        # Global Ctrl+S kısayolunu ayarla
        keyboard.add_hotkey('ctrl+s', self.take_screenshot)
        print("Ctrl+S kısayolu etkin. Uygulama arka planda olsa bile çalışır.")

        # Eğer varsa şablonları yükle
        if self.templates:
            print(f"Başlangıçta {len(self.templates)} şablon yüklendi.")

    # --- Yeni Şablon Yönetimi Metotları ---

    def load_templates_from_file(self):
        """Dosyadan şablonları yükler."""
        if os.path.exists(self.TEMPLATE_FILE):
            try:
                with open(self.TEMPLATE_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Şablon dosyası yüklenirken hata: {e}")
                return {}
        return {}

    def save_templates_to_file(self):
        """Şablonları dosyaya kaydeder."""
        try:
            with open(self.TEMPLATE_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.templates, f, ensure_ascii=False, indent=4)
            self.status_label.config(text=f"Şablonlar '{self.TEMPLATE_FILE}' dosyasına kaydedildi.")
        except Exception as e:
            messagebox.showerror("Hata", f"Şablon dosyası kaydedilemedi: {e}")

    def toggle_template_recording(self):
        if not self.is_template_recording:
            # Kaydı Başlat
            name = simpledialog.askstring("Şablon Adı", "Kaydedilecek şablonun adını girin:")
            if name:
                self.current_template_name = name
                self.template_patterns_to_record = []
                self.is_template_recording = True
                self.status_label.config(
                    text=f"Şablon kaydı BAŞLATILDI: '{name}'. Kırpmalar V ile kaydedildikçe desenler alınacak.")
                self.btn_template_record.config(text="Şablon Kaydını DURDUR (T)", bg="red", fg="white")
            else:
                self.current_template_name = ""
        else:
            # Kaydı Durdur
            if self.template_patterns_to_record:
                self.templates[self.current_template_name] = self.template_patterns_to_record
                self.save_templates_to_file()
                messagebox.showinfo("Şablon Kaydı Tamamlandı",
                                    f"'{self.current_template_name}' şablonu {len(self.template_patterns_to_record)} resim deseniyle kaydedildi.")
            else:
                messagebox.showwarning("Uyarı", "Hiçbir desen kaydedilmedi.")

            self.is_template_recording = False
            self.template_patterns_to_record = []
            self.current_template_name = ""
            self.status_label.config(text="Şablon kaydı DURDURULDU.")
            self.btn_template_record.config(text="Şablon Kaydını BAŞLAT/DURDUR (T)", bg="SystemButtonFace", fg="black")

    def prompt_template_application(self):
        if not self.templates:
            messagebox.showinfo("Uyarı", "Kayıtlı şablon bulunmamaktadır.")
            return

        template_names = "\n".join(self.templates.keys())
        # Kullanıcıdan şablon adını sor
        name = simpledialog.askstring("Şablon Uygula",
                                      f"Uygulanacak şablonun adını girin:\nKayıtlılar:\n{template_names}")

        if name in self.templates:
            # Kullanıcıdan uygulama modunu sor
            mode = simpledialog.askstring("Uygulama Modu",
                                          "Şablon kaç resime uygulansın?\n\n"
                                          "1. **0** (veya Boş): Kitapçık/Seri Modu (Şablon bittiğinde durur).\n"
                                          "2. **1-999:** Tekrar Eden Mod (İlk sayfadaki desen, girilen sayıdaki resime uygulanır.).\n"
                                          "Lütfen bir sayı girin (0, 1, 50, vb.):", initialvalue="0")

            if mode is None: return  # İptal edildi

            try:
                count = int(mode.strip() or 0)
            except ValueError:
                messagebox.showerror("Hata", "Geçersiz sayı formatı.")
                return

            self.template_to_apply = self.templates[name]
            self.applied_count = 0

            if count == 0:
                self.template_application_mode = "sequential"
                self.repeating_template_count = len(self.template_to_apply)  # Şablon uzunluğu kadar uygula
                self.status_label.config(
                    text=f"Şablon uygulaması: '{name}' - Seri Modu. Toplam {self.repeating_template_count} desen uygulanacak.")
            elif count > 0:
                self.template_application_mode = "repeating"
                # Tekrar Eden Mod: Sadece ilk deseni al, tekrar sayısını ayarla
                if not self.template_to_apply:
                    messagebox.showerror("Hata", "Seçilen şablon boş.")
                    return
                self.template_to_apply = [self.template_to_apply[0]]
                self.repeating_template_count = count
                self.status_label.config(
                    text=f"Şablon uygulaması: '{name}' - Tekrar Eden Mod. İlk desen {count} resime uygulanacak.")
            else:
                self.template_application_mode = "none"
                messagebox.showerror("Hata", "Geçersiz uygulama sayısı.")
                return

            # Eğer klasör yüklüyse, otomatik olarak uygulamaya başla
            if self.image_paths and self.current_image_index != -1:
                self.load_image_and_apply_template(self.image_paths[self.current_image_index])
            else:
                messagebox.showinfo("Bilgi", "Şablon hazır. Klasör yükleyip sonraki resme geçiniz.")
        else:
            messagebox.showerror("Hata", f"'{name}' adında şablon bulunamadı.")

    def apply_template_pattern(self, pattern_index):
        """Mevcut resme kayıtlı bir şablon desenini uygular."""
        if self.template_application_mode == "none": return

        if self.template_application_mode == "repeating":
            pattern_index = 0  # Tekrar eden modda her zaman ilk deseni kullan

        if pattern_index >= len(self.template_to_apply):
            print("Şablon deseni kalmadı.")
            return

        pattern = self.template_to_apply[pattern_index]

        # Tüm mevcut seçimleri temizle
        self.selected_regions = {"soru": [], "siklar": []}
        self.history = []
        self.current_answers = {}
        self.option_layout.set(pattern["layout"])

        # Seçilen bölgeleri yükle
        self.selected_regions["soru"] = pattern["soru"]
        self.selected_regions["siklar"] = pattern["siklar"]

        # Şablon uygulandığı için cevapları '?' olarak ayarla (Cevap sorma özelliğini geçersiz kılar)
        for i in range(len(self.selected_regions["soru"])):
            self.current_answers[i] = '?'

        # Seçimleri çiz
        self.redraw_selections()

        if self.current_image_index != -1:
            self.status_label.config(
                text=f"Şablon deseni ({pattern_index + 1}) uygulandı. Uygulama: {self.applied_count + 1}/{self.repeating_template_count}")
        else:
            self.status_label.config(text=f"Şablon deseni ({pattern_index + 1}) uygulandı.")

    # --- Mevcut Metotların Güncellenmesi ---

    def save_and_next_on_key(self, event=None):
        """V tuşu ile kaydetme ve otomatik sonraki resme geçme işlevi."""
        load_next = bool(self.image_paths)
        if self.is_template_recording:
            # Eğer şablon kaydediliyorsa, önce deseni kaydet ve sonra kırpma işlemini yap
            pattern = {
                "soru": self.selected_regions["soru"],
                "siklar": self.selected_regions["siklar"],
                "layout": self.option_layout.get()
            }
            if pattern["soru"]:
                self.template_patterns_to_record.append(pattern)
                self.status_label.config(text=f"Şablon için {len(self.template_patterns_to_record)}. desen kaydedildi.")
            else:
                messagebox.showwarning("Uyarı", "Şablon kaydı aktif ama soru alanı seçilmedi. Desen atlandı.")

        self.save_current_crops(load_next=load_next)

    def take_screenshot(self):
        """Ekran görüntüsü alır ve uygulamayı ön plana getirir."""
        self.master.iconify()
        time.sleep(0.2)

        try:
            screenshot = ImageGrab.grab(all_screens=True)
            open_cv_image = np.array(screenshot)
            open_cv_image = open_cv_image[:, :, ::-1].copy()

            self.master.deiconify()
            self.master.lift()
            self.master.attributes('-topmost', True)
            self.master.after_idle(self.master.attributes, '-topmost', False)

            self.load_image_from_cv2(open_cv_image)

        except Exception as e:
            self.master.deiconify()
            self.master.lift()
            self.master.attributes('-topmost', True)
            self.master.after_idle(self.master.attributes, '-topmost', False)
            messagebox.showerror("Hata", f"Ekran görüntüsü alınırken bir hata oluştu: {e}")

    def load_image_from_cv2(self, cv2_image):
        # ... (mevcut kod aynı kalır)
        self.selected_regions = {"soru": [], "siklar": []}
        self.history = []
        self.current_answers = {}
        self.canvas.delete("all")
        self.temp_rect_id = None
        self.is_moving = False
        self.is_dragging_line = False
        self.dragged_line_info = None
        self.moving_rect_type = None
        self.canvas_rect_ids = {"soru": [], "siklar": []}
        self.canvas_line_ids = []

        self.original_image = cv2_image

        self.on_resize(tk.Event())

        self.question_label.config(text="Ekran Görüntüsü")
        self.status_label.config(text="Ekran görüntüsü başarıyla yüklendi.")
        self.btn_soru.config(state=tk.NORMAL)
        self.btn_siklar.config(state=tk.NORMAL if self.selected_regions["soru"] else tk.DISABLED)
        self.previous_image_button.config(state=tk.DISABLED)
        self.next_image_button.config(state=tk.DISABLED)

    def on_resize(self, event):
        if self.original_image is None: return
        new_width = self.canvas.winfo_width()
        new_height = self.canvas.winfo_height()
        pil_image = Image.fromarray(cv2.cvtColor(self.original_image, cv2.COLOR_BGR2RGB))
        self.display_image = self.resize_image_to_fit_canvas(pil_image, new_width, new_height)
        self.photo_image = ImageTk.PhotoImage(self.display_image)
        self.canvas.delete("all")
        img_x = (new_width - self.display_image.width) / 2
        img_y = (new_height - self.display_image.height) / 2
        self.image_display_coords = (img_x, img_y, self.display_image.width, self.display_image.height)
        self.canvas.create_image(img_x, img_y, anchor=tk.NW, image=self.photo_image)
        self.redraw_selections()

    def resize_image_to_fit_canvas(self, pil_image, max_width, max_height):
        img_width, img_height = pil_image.size
        if max_width <= 0 or max_height <= 0: return pil_image
        ratio = min(max_width / img_width, max_height / img_height)
        new_size = (int(img_width * ratio), int(img_height * ratio))
        return pil_image.resize(new_size, Image.Resampling.LANCZOS)

    def load_image(self, file_path):
        """Resmi yükler ve arayüzü hazırlar. Şablon uygulamaz."""
        self.selected_regions = {"soru": [], "siklar": []}
        self.history = []
        self.current_answers = {}
        self.canvas.delete("all")
        self.temp_rect_id = None
        self.is_moving = False
        self.is_dragging_line = False
        self.dragged_line_info = None
        self.moving_rect_type = None
        self.canvas_rect_ids = {"soru": [], "siklar": []}
        self.canvas_line_ids = []

        try:
            with open(file_path, 'rb') as f:
                np_buffer = np.frombuffer(f.read(), dtype=np.uint8)
            self.original_image = cv2.imdecode(np_buffer, cv2.IMREAD_COLOR)

            if self.original_image is None: raise ValueError("Görüntü yüklenemedi")

            self.on_resize(tk.Event())

            self.question_label.config(text=f"Resim: {self.current_image_index + 1}/{len(self.image_paths)}")
            self.status_label.config(text=f"Yüklendi: {os.path.basename(file_path)}")
            self.btn_soru.config(state=tk.NORMAL)
            self.btn_siklar.config(state=tk.NORMAL if self.selected_regions["soru"] else tk.DISABLED)
            self.previous_image_button.config(state=tk.NORMAL)
            self.next_image_button.config(state=tk.NORMAL)
            if self.current_image_index == 0:
                self.previous_image_button.config(state=tk.DISABLED)
            if self.current_image_index == len(self.image_paths) - 1:
                self.next_image_button.config(state=tk.DISABLED)

        except Exception as e:
            self.status_label.config(text=f"Hata: {e}")
            self.original_image = None

    def get_default_splits(self, layout):
        v_splits, h_splits = [], []
        if layout == "1x3":
            v_splits = [1 / 3, 2 / 3]
        elif layout == "3x1":
            h_splits = [1 / 3, 2 / 3]
        elif layout == "1x4":
            v_splits = [0.25, 0.5, 0.75]
        elif layout == "4x1":
            h_splits = [0.25, 0.5, 0.75]
        elif layout == "2x2":
            v_splits = [0.5]
            h_splits = [0.5]
        return v_splits, h_splits

    def update_layout(self):
        layout = self.option_layout.get()
        if not layout:
            return
        v_splits, h_splits = self.get_default_splits(layout)
        for region_data in self.selected_regions["siklar"]:
            region_data["vertical_splits"] = v_splits.copy()
            region_data["horizontal_splits"] = h_splits.copy()
        self.redraw_selections()

    def reset_question_counter(self):
        self.question_counter = 0
        self.status_label.config(text="Soru sayacı sıfırlandı.")
        messagebox.showinfo("Sayaç Sıfırlandı", "Soru sayacı sıfırlandı.")

    def select_correct_answer(self, question_index):
        """Kullanıcıdan seçilen soru için doğru cevabı soran diyalog penceresi açar (Checkbox)."""

        # Eğer şablon kaydı açıksa veya uygulama modundaysa cevap sorma.
        if not self.should_ask_for_answers or self.is_template_recording or self.template_to_apply:
            self.current_answers[question_index] = '?'
            return

        question_display_num = question_index + 1
        valid_options = ['A', 'B', 'C', 'D', 'E']

        # Yeni Toplevel penceresi oluşturma
        dialog = tk.Toplevel(self.master)
        dialog.title(f"Doğru Cevap Seçimi - Soru {question_display_num}")
        dialog.geometry("350x100")
        dialog.transient(self.master)  # Ana pencereye bağlı kalmasını sağla
        dialog.grab_set()  # Ana pencere etkileşimini engelle

        # Pencere kapatma olayında cevabı '?' olarak kaydetme
        dialog.protocol("WM_DELETE_WINDOW", lambda: save_and_close('?'))

        tk.Label(dialog, text=f"{question_display_num}. Soru için doğru cevabı seçin:",
                 font=('Arial', 10, 'bold')).pack(pady=10)

        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=5)

        def save_and_close(selected_answer):
            self.current_answers[question_index] = selected_answer.lower()
            if selected_answer != '?':
                self.status_label.config(text=f"{question_display_num}. Soru cevabı ({selected_answer}) kaydedildi.")
            else:
                self.status_label.config(text=f"{question_display_num}. Soru cevabı iptal edildi ('?').")
            dialog.grab_release()
            dialog.destroy()  # Seçim yapıldıktan sonra otomatik kapanır

        for option in valid_options:
            tk.Button(
                btn_frame,
                text=option,
                width=4,
                command=lambda opt=option: save_and_close(opt)
            ).pack(side=tk.LEFT, padx=5)

        # Dialog penceresi kapanana kadar bekletir.
        self.master.wait_window(dialog)

        # Eğer kullanıcı pencereyi kapatırsa ve henüz cevap kaydedilmediyse (protocol tetiklenir)
        # Amaçlanan şey, protocol ile save_and_close('?') çağrılmasını sağlamaktır.
        if question_index not in self.current_answers:
            self.current_answers[question_index] = '?'
            self.status_label.config(text=f"{question_display_num}. Soru cevabı iptal edildi ('?').")

    def on_button_release(self, event):
        if self.is_dragging_line:
            self.is_dragging_line = False
            self.dragged_line_info = None
            self.canvas.config(cursor="cross")
            self.status_label.config(text="Ayırıcı konumu güncellendi.")
            return

        if self.is_moving:
            self.is_moving = False
            self.moving_rect_type = None
            self.canvas.config(cursor="cross")
            self.status_label.config(text="Alan taşıma tamamlandı.")
            return

        if self.original_image is None or self.current_selection_type is None:
            return

        if self.current_selection_type == "siklar" and not self.selected_regions["soru"]:
            messagebox.showwarning("Hata", "Önce bir soru alanı seçmelisiniz.")
            if self.temp_rect_id: self.canvas.delete(self.temp_rect_id)
            self.temp_rect_id = None
            return

        end_x, end_y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        x1, y1 = min(self.start_x, end_x), min(self.start_y, end_y)
        x2, y2 = max(self.start_x, end_x), max(self.start_y, end_y)

        if x2 - x1 < 5 or y2 - y1 < 5:
            if self.temp_rect_id: self.canvas.delete(self.temp_rect_id)
            self.temp_rect_id = None
            return

        original_x1, original_y1, original_x2, original_y2 = self._canvas_to_original_coords(x1, y1, x2, y2)
        w, h = original_x2 - original_x1, original_y2 - original_y1
        new_coords = (original_x1, original_y1, w, h)

        if self.current_selection_type == "soru":
            new_question_index = len(self.selected_regions["soru"])

            self.selected_regions["soru"].append(new_coords)
            self.history.append(("soru", new_question_index, None))

            # Soru alanı seçildiğinde doğru cevabı sor
            self.master.after(10, lambda: self.select_correct_answer(new_question_index))


        elif self.current_selection_type == "siklar":
            layout = self.option_layout.get()
            if not layout:
                messagebox.showwarning("Düzen Seçilmedi", "Lütfen şıklar için bir düzen seçin (2x2, 1x4, vs.).")
                if self.temp_rect_id: self.canvas.delete(self.temp_rect_id)
                self.temp_rect_id = None
                return

            v_splits, h_splits = self.get_default_splits(layout)
            region_data = {
                "coords": new_coords,
                "vertical_splits": v_splits,
                "horizontal_splits": h_splits
            }
            self.selected_regions["siklar"].append(region_data)
            self.history.append(("siklar", len(self.selected_regions["siklar"]) - 1, None))

        self.status_label.config(text=f"'{self.current_selection_type.upper()}' alanı kaydedildi.")
        if self.temp_rect_id:
            self.canvas.delete(self.temp_rect_id)
            self.temp_rect_id = None
        self.redraw_selections()
        self.canvas.config(cursor="cross")
        self.btn_siklar.config(state=tk.NORMAL if self.selected_regions["soru"] else tk.DISABLED)

    # EKSİK OLAN on_button_press METODU BURADA
    def on_button_press(self, event):
        if self.original_image is None: return

        canvas_x, canvas_y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

        # 1. Ayırıcı Sürükleme Kontrolü
        for line_info in self.canvas_line_ids:
            line_id = line_info['id']
            try:
                x1, y1, x2, y2 = self.canvas.coords(line_id)
            except ValueError:
                continue

            is_close = False
            if line_info['orientation'] == 'v':
                if abs(canvas_x - x1) < 5 and y1 <= canvas_y <= y2:
                    is_close = True
                    self.canvas.config(cursor="sb_v_double_arrow")
            else:
                if abs(canvas_y - y1) < 5 and x1 <= canvas_x <= x2:
                    is_close = True
                    self.canvas.config(cursor="sb_h_double_arrow")

            if is_close:
                self.is_dragging_line = True
                self.dragged_line_info = line_info
                self.status_label.config(text="Ayırıcıyı sürükleyin...")
                return

        # 2. Alan Taşıma Kontrolü
        for region_type, region_list in self.selected_regions.items():
            for i, region_data in enumerate(region_list):
                coords = region_data if region_type == "soru" else region_data["coords"]
                if coords:
                    display_x1, display_y1, display_x2, display_y2 = self._get_display_coords(coords)
                    if display_x1 <= canvas_x <= display_x2 and display_y1 <= canvas_y <= display_y2:
                        self.is_moving = True
                        self.moving_rect_type = (region_type, i)
                        self.move_offset_x = canvas_x - display_x1
                        self.move_offset_y = canvas_y - display_y1
                        self.canvas.config(cursor="fleur")
                        self.status_label.config(text=f"'{region_type.upper()}' alanı taşınıyor.")
                        return

        # 3. Yeni Alan Seçimi Başlatma
        if self.current_selection_type:
            self.start_x = canvas_x
            self.start_y = canvas_y
            if self.temp_rect_id: self.canvas.delete(self.temp_rect_id)
            self.temp_rect_id = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y,
                                                             outline="red", width=2)
            self.is_moving = False
            self.moving_rect_type = None

    def on_mouse_drag(self, event):
        if self.original_image is None: return

        canvas_x, canvas_y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)

        if self.is_dragging_line and self.dragged_line_info:
            info = self.dragged_line_info
            region_idx = info['region_index']
            split_idx = info['split_index']
            orientation = info['orientation']

            region_data = self.selected_regions["siklar"][region_idx]
            x, y, w, h = region_data["coords"]
            d_x1, d_y1, d_x2, d_y2 = self._get_display_coords((x, y, w, h))
            d_w, d_h = d_x2 - d_x1, d_y2 - d_y1

            if orientation == 'v':
                new_ratio = (canvas_x - d_x1) / d_w
                new_ratio = max(0.01, min(0.99, new_ratio))
                region_data["vertical_splits"][split_idx] = new_ratio
                region_data["vertical_splits"].sort()
            else:
                new_ratio = (canvas_y - d_y1) / d_h
                new_ratio = max(0.01, min(0.99, new_ratio))
                region_data["horizontal_splits"][split_idx] = new_ratio
                region_data["horizontal_splits"].sort()

            self.redraw_selections()
            return

        if self.is_moving and self.moving_rect_type:
            region_type, index = self.moving_rect_type

            x, y, w, h = self.selected_regions[region_type][index] if region_type == "soru" else \
                self.selected_regions[region_type][index]["coords"]

            # Convert canvas coordinates to original image coordinates
            new_original_x1, new_original_y1, _, _ = self._canvas_to_original_coords(canvas_x - self.move_offset_x,
                                                                                     canvas_y - self.move_offset_y, 0,
                                                                                     0)

            # Ensure the new coordinates are within the image boundaries
            img_w, img_h = self.original_image.shape[1], self.original_image.shape[0]
            new_original_x1 = max(0, min(new_original_x1, img_w - w))
            new_original_y1 = max(0, min(new_original_y1, img_h - h))

            new_coords = (new_original_x1, new_original_y1, w, h)

            if region_type == "soru":
                self.selected_regions[region_type][index] = new_coords
            else:
                self.selected_regions[region_type][index]["coords"] = new_coords

            self.redraw_selections()
            return

        if self.temp_rect_id:
            self.canvas.coords(self.temp_rect_id, self.start_x, self.start_y, canvas_x, canvas_y)

    def redraw_selections(self):
        self.canvas.delete("selection_rects")
        self.canvas_rect_ids = {"soru": [], "siklar": []}
        self.canvas_line_ids = []

        for coords in self.selected_regions["soru"]:
            if coords:
                d_x1, d_y1, d_x2, d_y2 = self._get_display_coords(coords)
                rect_id = self.canvas.create_rectangle(d_x1, d_y1, d_x2, d_y2,
                                                       outline="blue", width=2, tags="selection_rects")
                self.canvas_rect_ids["soru"].append(rect_id)

        for i, region_data in enumerate(self.selected_regions["siklar"]):
            coords = region_data["coords"]
            if coords:
                d_x1, d_y1, d_x2, d_y2 = self._get_display_coords(coords)
                rect_id = self.canvas.create_rectangle(d_x1, d_y1, d_x2, d_y2,
                                                       outline="green", width=2, tags="selection_rects")
                self.canvas_rect_ids["siklar"].append(rect_id)
                self.visualize_options_split(d_x1, d_y1, d_x2, d_y2, region_data, i)

    def visualize_options_split(self, x1, y1, x2, y2, region_data, region_index):
        width, height = x2 - x1, y2 - y1

        for i, ratio in enumerate(region_data["vertical_splits"]):
            line_x = x1 + width * ratio
            line_id = self.canvas.create_line(line_x, y1, line_x, y2, fill="green", width=2, dash=(4, 2),
                                              tags="selection_rects")
            self.canvas_line_ids.append({
                "id": line_id,
                "region_index": region_index,
                "split_index": i,
                "orientation": "v"
            })

        for i, ratio in enumerate(region_data["horizontal_splits"]):
            line_y = y1 + height * ratio
            line_id = self.canvas.create_line(x1, line_y, x2, line_y, fill="green", width=2, dash=(4, 2),
                                              tags="selection_rects")
            self.canvas_line_ids.append({
                "id": line_id,
                "region_index": region_index,
                "split_index": i,
                "orientation": "h"
            })

    def process_options_area(self, region_data):
        x, y, w, h = region_data["coords"]
        v_splits = [0.0] + sorted(region_data["vertical_splits"]) + [1.0]
        h_splits = [0.0] + sorted(region_data["horizontal_splits"]) + [1.0]

        options = {}
        option_names = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p']
        idx = 0

        for row in range(len(h_splits) - 1):
            oy = y + h * h_splits[row]
            oh = h * (h_splits[row + 1] - h_splits[row])

            for col in range(len(v_splits) - 1):
                ox = x + w * v_splits[col]
                ow = w * (v_splits[col + 1] - v_splits[col])

                if idx < len(option_names):
                    options[option_names[idx]] = (ox, oy, ow, oh)
                    idx += 1
                else:
                    break
            if idx >= len(option_names):
                break

        return options

    def save_current_crops(self, load_next=False):

        num_questions = len(self.selected_regions["soru"])

        if num_questions == 0 and not self.selected_regions["siklar"]:
            messagebox.showwarning("Uyarı", "Hiçbir alan seçilmedi.")
            return False

        if self.selected_regions["siklar"] and num_questions != len(self.selected_regions["siklar"]):
            messagebox.showwarning("Uyarı", "Her soru için bir şık alanı seçmelisiniz.")
            return False

        if self.selected_regions["siklar"] and not self.option_layout.get():
            messagebox.showwarning("Uyarı", "Şık düzeni seçilmedi.")
            return False

        # Cevap anahtarı soruluyorsa kontrol et, sorulmuyorsa '?' kabul et
        if self.should_ask_for_answers and not self.template_to_apply:  # Şablon uygulanıyorsa sorma
            missing_answers = [i + 1 for i in range(num_questions) if
                               i not in self.current_answers or self.current_answers[i] == '?']
            if missing_answers:
                if not messagebox.askyesno("Cevap Eksik",
                                           f"{', '.join(map(str, missing_answers))}. soruların cevabı girilmemiş veya iptal edilmiş. Cevap anahtarına '?' olarak kaydedilecek. Devam etmek istiyor musunuz?"):
                    return False
        else:
            # Cevap sorulmuyorsa veya şablon uygulanıyorsa, tüm cevapları '?' olarak ayarla
            for i in range(num_questions):
                if i not in self.current_answers:
                    self.current_answers[i] = '?'

        KAYIT_KLASORU = "kesilen_resimler"
        CEVAP_DOSYASI = "cevaplar.txt"

        if not os.path.exists(KAYIT_KLASORU):
            os.makedirs(KAYIT_KLASORU)

        saved_count = 0
        success = True

        new_answers = []

        for i, soru_coords in enumerate(self.selected_regions["soru"]):
            self.question_counter += 1
            q_num = self.question_counter
            soru_adi = f"soru_{q_num}"

            answer = self.current_answers.get(i, '?')

            try:
                x, y, w, h = soru_coords
                cropped = self.original_image[int(y):int(y + h), int(x):int(x + w)]
                # DEĞİŞİKLİK 1: PNG yerine WEBP formatında kaydet
                cv2.imwrite(os.path.join(KAYIT_KLASORU, f"{soru_adi}.jpg"), cropped)
                saved_count += 1

                # Cevap formatı 1:A, 2:B şeklinde (iki nokta üst üste)
                new_answers.append(f"{q_num}:{answer.upper()}")

            except Exception as e:
                print(f"Hata: {soru_adi} kaydedilemedi: {e}")
                success = False

            if i < len(self.selected_regions["siklar"]):
                siklar_data = self.selected_regions["siklar"][i]
                options = self.process_options_area(siklar_data)

                for key, opt_coords in options.items():
                    try:
                        x, y, w, h = opt_coords
                        cropped = self.original_image[int(y):int(y + h), int(x):int(x + w)]
                        sik_adi = f"{key}_{q_num}"
                        # DEĞİŞİKLİK 2: PNG yerine WEBP formatında kaydet
                        cv2.imwrite(os.path.join(KAYIT_KLASORU, f"{sik_adi}.jpg"), cropped)
                        saved_count += 1
                    except Exception as e:
                        print(f"Hata: {key}_{q_num} kaydedilemedi: {e}")
                        success = False

        if saved_count > 0 and success:

            try:
                with open(CEVAP_DOSYASI, 'a', encoding='utf-8') as f:
                    for answer_line in new_answers:
                        f.write(answer_line + '\n')
                self.status_label.config(
                    text=f"BAŞARILI: {saved_count} parça ve {len(new_answers)} cevap kaydedildi. (WEBP)")
            except Exception as e:
                messagebox.showerror("Hata", f"Cevap anahtarı kaydedilemedi: {e}")

            # Kayıt sonrası temizlik
            self.selected_regions = {"soru": [], "siklar": []}
            self.history = []
            self.current_answers = {}
            self.redraw_selections()
            self.btn_siklar.config(state=tk.DISABLED)

            if load_next:
                self.load_next_image()

            return True
        elif not success:
            messagebox.showerror("Hata", "Bazı kırpmalar kaydedilemedi. Konsolu kontrol edin.")
            return False

        return False

    def load_image_and_apply_template(self, file_path):
        """Resmi yükler ve şablon uygulama modundaysa şablonu uygular."""
        if file_path is None and not self.image_paths: return

        if file_path is not None:
            # Resim yükleme
            self.load_image(file_path)  # Mevcut load_image metodunu kullan (seçimleri temizler)

        # Şablon uygulama kontrolü
        if self.template_to_apply is not None:
            if self.applied_count < self.repeating_template_count:

                # Hangi deseni kullanacağımızı belirle
                if self.template_application_mode == "sequential":
                    pattern_idx = self.applied_count  # 0, 1, 2, 3, 4 (Seri modda her resim için sıradaki deseni kullan)
                elif self.template_application_mode == "repeating":
                    pattern_idx = 0  # Tekrar eden modda her zaman ilk deseni kullan
                else:
                    pattern_idx = -1  # Uygulama yok

                if pattern_idx != -1:
                    self.apply_template_pattern(pattern_idx)
                    self.applied_count += 1

                # Eğer sequential modda şablon bittiyse (5 resimlik şablon ve 6. resim), uygulamayı durdur.
                if self.template_application_mode == "sequential" and self.applied_count >= len(
                        self.templates_to_apply):
                    self.template_to_apply = None
                    self.template_application_mode = "none"
                    self.status_label.config(text="Seri şablon bitti. Uygulama modu durduruldu.")
            else:
                # Uygulama sayısı doldu.
                self.template_to_apply = None
                self.template_application_mode = "none"
                self.status_label.config(text="Şablon uygulama sayısı tamamlandı. Uygulama modu durduruldu.")

    def load_image_folder(self):
        folder_path = filedialog.askdirectory()
        if not folder_path: return

        # Cevap anahtarı sorusu
        self.should_ask_for_answers = messagebox.askyesno(
            "Cevap Anahtarı Oluşturma",
            "Bu klasördeki resimler için cevap anahtarı oluşturulacak mı?\n(Evet: Her soru için cevap sorulur, Hayır: Cevap sorulmaz.)"
        )

        if not self.should_ask_for_answers:
            messagebox.showinfo("Bilgi", "Cevap anahtarı sorulmayacaktır. Tüm cevaplar '?' olarak kaydedilecektir.")
            # Sayacı sıfırlama, yeni bir iş akışına başlandığı varsayılır
            self.question_counter = 0
        else:
            self.question_counter = 0

        self.image_paths = []
        supported_formats = (".jpg", ".jpeg", ".png", ".bmp", ".tiff")
        for f in os.listdir(folder_path):
            if f.lower().endswith(supported_formats):
                self.image_paths.append(os.path.join(folder_path, f))

        def natural_sort_key(s):
            return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', os.path.basename(s))]

        self.image_paths.sort(key=natural_sort_key)

        if not self.image_paths:
            messagebox.showwarning("Uyarı", "Seçilen klasörde resim bulunamadı.")
            return

        self.current_image_index = -1
        # İlk resmi yükler ve varsa şablonu uygulamayı dener
        self.load_next_image()

    def load_next_image(self):
        if self.current_image_index < len(self.image_paths) - 1:
            self.current_image_index += 1
            self.load_image_and_apply_template(self.image_paths[self.current_image_index])
            self.previous_image_button.config(state=tk.NORMAL)
            self.next_image_button.config(state=tk.NORMAL)
        else:
            self.next_image_button.config(state=tk.DISABLED)
            if self.image_paths:
                messagebox.showinfo("Tamamlandı", "Tüm resimler işlendi!")

    def load_previous_image(self):
        if self.current_image_index > 0:
            self.current_image_index -= 1
            self.load_image_and_apply_template(self.image_paths[self.current_image_index])
            self.previous_image_button.config(state=tk.NORMAL)
            self.next_image_button.config(state=tk.NORMAL)
        else:
            self.previous_image_button.config(state=tk.DISABLED)
            messagebox.showwarning("Uyarı", "Bu ilk resim.")

    def set_selection_type(self, selection_type):
        self.current_selection_type = selection_type
        self.status_label.config(text=f"'{selection_type.upper()}' alanı seçiliyor.")
        self.canvas.config(cursor="cross")

    def _canvas_to_original_coords(self, x1, y1, x2, y2):
        if self.original_image is None or self.display_image is None:
            return 0, 0, 0, 0

        img_w, img_h = self.original_image.shape[1], self.original_image.shape[0]
        disp_w, disp_h = self.image_display_coords[2], self.image_display_coords[3]

        if disp_w == 0 or disp_h == 0: return 0, 0, 0, 0

        x_offset = self.image_display_coords[0]
        y_offset = self.image_display_coords[1]

        scale_x = img_w / disp_w
        scale_y = img_h / disp_h

        original_x1 = int((x1 - x_offset) * scale_x)
        original_y1 = int((y1 - y_offset) * scale_y)
        original_x2 = int((x2 - x_offset) * scale_x)
        original_y2 = int((y2 - y_offset) * scale_y)

        original_x1 = max(0, min(original_x1, img_w))
        original_y1 = max(0, min(original_y1, img_h))
        original_x2 = max(0, min(original_x2, img_w))
        original_y2 = max(0, min(original_y2, img_h))

        return (original_x1, original_y1, original_x2, original_y2)

    def _get_display_coords(self, original_coords):
        ox, oy, ow, oh = original_coords
        if self.original_image is None or self.display_image is None:
            return 0, 0, 0, 0

        img_w, img_h = self.original_image.shape[1], self.original_image.shape[0]
        disp_w, disp_h = self.image_display_coords[2], self.image_display_coords[3]

        if img_w == 0 or img_h == 0: return 0, 0, 0, 0

        x_offset = self.image_display_coords[0]
        y_offset = self.image_display_coords[1]

        scale_x_inv = disp_w / img_w
        scale_y_inv = disp_h / img_h

        display_x1 = ox * scale_x_inv + x_offset
        display_y1 = oy * scale_y_inv + y_offset
        display_x2 = (ox + ow) * scale_x_inv + x_offset
        display_y2 = (oy + oh) * scale_y_inv + y_offset

        return (display_x1, display_y1, display_x2, display_y2)

    def undo_last_selection(self, event=None):
        if not self.history:
            messagebox.showinfo("Geri Al", "Geri alınacak bir seçim yok.")
            return

        last_action = self.history.pop()
        region_type, index, old_data = last_action

        if old_data is None:
            self.selected_regions[region_type].pop(index)

            if region_type == "soru":
                # Soru alanını geri alırken, cevabını da temizle
                # Pop yapıldığı için indexler değişir, ancak sadece sonuncuyu sildiğimiz için bu geçici çözüm yeterli.
                if index in self.current_answers:
                    del self.current_answers[index]

                # Cevap sözlüğündeki indexlerin kaymasını düzelt
                # Pop edilen index'ten sonraki tüm indexleri bir geri kaydır.
                keys_to_update = sorted([k for k in self.current_answers.keys() if k > index])
                for key in keys_to_update:
                    self.current_answers[key - 1] = self.current_answers.pop(key)


        else:
            self.selected_regions[region_type][index] = old_data

        self.status_label.config(text=f"Son '{region_type.upper()}' işlemi geri alındı.")
        self.redraw_selections()


if __name__ == "__main__":
    root = tk.Tk()
    app = ImageCropperApp(root)
    root.mainloop()