import wx
import os
from PIL import Image

def hide_message(img_path, msg, out_path):
    if msg is None: msg = ""
    img = Image.open(img_path).convert("RGB")
    pixels = list(img.getdata())
    msg += "#####"
    bits = ''.join(format(ord(c), '08b') for c in msg)
    if len(bits) > len(pixels) * 3:
        raise ValueError("Message too long for this image")
    idx = 0
    new_pixels = []
    for pixel in pixels:
        p = list(pixel)
        for i in range(3):
            if idx < len(bits):
                p[i] = (p[i] & ~1) | int(bits[idx])
                idx += 1
        new_pixels.append(tuple(p))
    out_img = Image.new(img.mode, img.size)
    out_img.putdata(new_pixels)
    out_img.save(out_path, "PNG")

def retrieve_message(img_path):
    img = Image.open(img_path).convert("RGB")
    pixels = list(img.getdata())
    bits = ""
    for p in pixels:
        for i in range(3):
            bits += str(p[i] & 1)
    msg = ""
    for i in range(0, len(bits), 8):
        byte = bits[i:i+8]
        if len(byte) < 8: break
        msg += chr(int(byte, 2))
        if msg.endswith("#####"):
            return msg[:-5]
    return "No hidden message detected."

class HomePanel(wx.Panel):
    def __init__(self, parent, frame):
        super().__init__(parent)
        self.frame = frame
        sizer = wx.BoxSizer(wx.VERTICAL)
        title = wx.StaticText(self, label="Steganography Tool")
        title.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        btn_encode = wx.Button(self, label="Encode Message", size=(200, 50))
        btn_decode = wx.Button(self, label="Decode Message", size=(200, 50))
        btn_encode.Bind(wx.EVT_BUTTON, lambda e: self.frame.switch_to_encode())
        btn_decode.Bind(wx.EVT_BUTTON, lambda e: self.frame.switch_to_decode())
        sizer.AddStretchSpacer()
        sizer.Add(title, 0, wx.ALIGN_CENTER | wx.BOTTOM, 30)
        sizer.Add(btn_encode, 0, wx.ALIGN_CENTER | wx.BOTTOM, 15)
        sizer.Add(btn_decode, 0, wx.ALIGN_CENTER)
        sizer.AddStretchSpacer()
        self.SetSizer(sizer)

class BaseProcessPanel(wx.Panel):
    def __init__(self, parent, frame, title_text):
        super().__init__(parent)
        self.frame = frame
        self.current_image_path = None
        self.main_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.sidebar = wx.Panel(self, style=wx.SIMPLE_BORDER)
        self.sidebar.SetBackgroundColour(wx.Colour(240, 240, 240))
        side_sizer = wx.BoxSizer(wx.VERTICAL)
        lbl_preview = wx.StaticText(self.sidebar, label="Preview")
        self.image_ctrl = wx.StaticBitmap(self.sidebar, bitmap=wx.Bitmap(250, 250))
        self.image_ctrl.SetMinSize((250, 250))
        side_sizer.Add(lbl_preview, 0, wx.ALL | wx.ALIGN_CENTER, 5)
        side_sizer.Add(self.image_ctrl, 1, wx.EXPAND | wx.ALL, 5)
        self.sidebar.SetSizer(side_sizer)
        self.main_sizer.Add(self.sidebar, 0, wx.EXPAND | wx.ALL, 10)
        
        self.content_panel = wx.Panel(self)
        self.content_sizer = wx.BoxSizer(wx.VERTICAL)
        header_sizer = wx.BoxSizer(wx.HORIZONTAL)
        lbl_title = wx.StaticText(self.content_panel, label=title_text)
        lbl_title.SetFont(wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        btn_back = wx.Button(self.content_panel, label="< Back")
        btn_back.Bind(wx.EVT_BUTTON, lambda e: self.frame.switch_to_home())
        header_sizer.Add(lbl_title, 1, wx.ALIGN_CENTER_VERTICAL)
        header_sizer.Add(btn_back, 0, wx.ALIGN_CENTER_VERTICAL)
        self.content_sizer.Add(header_sizer, 0, wx.EXPAND | wx.BOTTOM, 20)
        
        file_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.file_txt = wx.TextCtrl(self.content_panel, style=wx.TE_READONLY)
        btn_browse = wx.Button(self.content_panel, label="Browse...")
        btn_browse.Bind(wx.EVT_BUTTON, self.on_browse)
        file_sizer.Add(self.file_txt, 1, wx.EXPAND | wx.RIGHT, 5)
        file_sizer.Add(btn_browse, 0)
        self.content_sizer.Add(wx.StaticText(self.content_panel, label="Select Image:"), 0, wx.BOTTOM, 5)
        self.content_sizer.Add(file_sizer, 0, wx.EXPAND | wx.BOTTOM, 15)

    def finish_layout(self):
        self.content_panel.SetSizer(self.content_sizer)
        self.main_sizer.Add(self.content_panel, 1, wx.EXPAND | wx.ALL, 10)
        self.SetSizer(self.main_sizer)

    def on_browse(self, event):
        wildcard = "Image files (*.png;*.jpg;*.jpeg;*.bmp)|*.png;*.jpg;*.jpeg;*.bmp"
        dialog = wx.FileDialog(self, "Choose an image", wildcard=wildcard, style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
        if dialog.ShowModal() == wx.ID_OK:
            path = dialog.GetPath()
            self.current_image_path = path
            self.file_txt.SetValue(path)
            self.update_preview(path)
        dialog.Destroy()

    def update_preview(self, path):
        try:
            pil_img = Image.open(path)
            pil_img.thumbnail((250, 250), Image.Resampling.LANCZOS)
            wx_image = wx.Image(pil_img.width, pil_img.height)
            wx_image.SetData(pil_img.convert("RGB").tobytes())
            self.image_ctrl.SetBitmap(wx_image.ConvertToBitmap())
            self.image_ctrl.GetParent().Layout()
        except Exception:
            pass

class EncodePanel(BaseProcessPanel):
    def __init__(self, parent, frame):
        super().__init__(parent, frame, "Encode Message")
        self.content_sizer.Add(wx.StaticText(self.content_panel, label="Secret Message:"), 0, wx.BOTTOM, 5)
        self.msg_txt = wx.TextCtrl(self.content_panel, style=wx.TE_MULTILINE, size=(-1, 100))
        self.content_sizer.Add(self.msg_txt, 0, wx.EXPAND | wx.BOTTOM, 15)
        btn_action = wx.Button(self.content_panel, label="Encode & Save Image")
        btn_action.Bind(wx.EVT_BUTTON, self.on_encode)
        self.content_sizer.Add(btn_action, 0, wx.ALIGN_RIGHT)
        self.finish_layout()

    def on_encode(self, event):
        if not self.current_image_path:
            wx.MessageBox("Please select an image.", "Error", wx.ICON_ERROR)
            return
        msg = self.msg_txt.GetValue()
        if not msg:
            wx.MessageBox("Please enter a message.", "Error", wx.ICON_ERROR)
            return
        save_dlg = wx.FileDialog(self, "Save Output", wildcard="PNG (*.png)|*.png", style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT, defaultFile="hidden.png")
        if save_dlg.ShowModal() == wx.ID_OK:
            try:
                wx.BeginBusyCursor()
                hide_message(self.current_image_path, msg, save_dlg.GetPath())
                wx.MessageBox("Saved successfully!", "Success", wx.ICON_INFORMATION)
            except Exception as e:
                wx.MessageBox(f"Error: {e}", "Error", wx.ICON_ERROR)
            finally:
                wx.EndBusyCursor()
        save_dlg.Destroy()

class DecodePanel(BaseProcessPanel):
    def __init__(self, parent, frame):
        super().__init__(parent, frame, "Decode Message")
        btn_action = wx.Button(self.content_panel, label="Decode Message")
        btn_action.Bind(wx.EVT_BUTTON, self.on_decode)
        self.content_sizer.Add(btn_action, 0, wx.ALIGN_RIGHT)
        self.finish_layout()

    def on_decode(self, event):
        if not self.current_image_path:
            wx.MessageBox("Please select an image.", "Error", wx.ICON_ERROR)
            return
        try:
            wx.BeginBusyCursor()
            msg = retrieve_message(self.current_image_path)
            wx.MessageBox(f"Hidden Message:\n\n{msg}", "Decoded Result", wx.ICON_INFORMATION)
        except Exception as e:
            wx.MessageBox(f"Error: {e}", "Error", wx.ICON_ERROR)
        finally:
            wx.EndBusyCursor()

class StegoFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title='Stego Tool', size=(600, 450))
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(self.sizer)
        self.switch_to_home()
        self.Centre()
        self.Show()

    def switch_to_home(self):
        self.sizer.Clear(True)
        self.sizer.Add(HomePanel(self, self), 1, wx.EXPAND)
        self.Layout()

    def switch_to_encode(self):
        self.sizer.Clear(True)
        self.sizer.Add(EncodePanel(self, self), 1, wx.EXPAND)
        self.Layout()

    def switch_to_decode(self):
        self.sizer.Clear(True)
        self.sizer.Add(DecodePanel(self, self), 1, wx.EXPAND)
        self.Layout()

if __name__ == '__main__':
    app = wx.App()
    frame = StegoFrame()
    app.MainLoop()