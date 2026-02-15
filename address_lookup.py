#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ระบบค้นหาที่อยู่
โปรแกรมค้นหาข้อมูลลูกค้าทรูจากเบอร์โทรศัพท์หรือหมายเลขบัตรประชาชน
รวม API logic จาก index.php ไว้ในไฟล์เดียว
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
import json
import re
import os
import time
from urllib.parse import urlencode, quote
import urllib3

# ปิด warning สำหรับ SSL verification
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class SFFAPI:
    """คลาสสำหรับจัดการ API ของ SFF"""
    
    def __init__(self):
        # Config
        self.SFF_LOGIN_URL = "https://sff-dealer.truecorp.co.th/login"
        self.SFF_SESSION_FILE = os.path.join(os.path.dirname(__file__), "session_sff.json")
        self.SFF_USERNAME = "10012599"
        self.SFF_PASSWORD = "Keawkeaw106*"
        self.SFF_SESSION_TTL = 6 * 60 * 60  # 6 hours
    
    def login_and_save_session(self):
        """Login และบันทึก session ลงไฟล์"""
        try:
            # Create new session for login
            login_session = requests.Session()
            login_session.headers.update({
                "User-Agent": "Mozilla/5.0"
            })
            
            login_data = {
                "username": self.SFF_USERNAME,
                "password": self.SFF_PASSWORD
            }
            
            response = login_session.post(
                self.SFF_LOGIN_URL,
                data=login_data,
                verify=False,
                allow_redirects=False,
                timeout=20
            )
            
            # Extract cookies from response headers (like PHP does)
            cookies = {}
            
            # Get cookies from session (requests handles Set-Cookie automatically)
            for cookie in login_session.cookies:
                cookies[cookie.name] = cookie.value
            
            data = {
                "timestamp": int(time.time()),
                "cookies": cookies
            }
            
            # Save to file
            with open(self.SFF_SESSION_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            return data
        
        except Exception as e:
            raise Exception(f"Login error: {str(e)}")
    
    def get_session(self):
        """ดึง session จากไฟล์ หรือ login ใหม่ถ้า expired"""
        if os.path.exists(self.SFF_SESSION_FILE):
            try:
                with open(self.SFF_SESSION_FILE, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                if data and 'timestamp' in data:
                    current_time = int(time.time())
                    if current_time - data['timestamp'] < self.SFF_SESSION_TTL:
                        return data
            except:
                pass
        
        # Session expired or not found, login again
        return self.login_and_save_session()
    
    def sff_request(self, url):
        """เรียก API ของ SFF"""
        session_data = self.get_session()
        cookies = session_data.get('cookies', {})
        
        # Create new session with cookies (like PHP curl with Cookie header)
        request_session = requests.Session()
        request_session.headers.update({
            "User-Agent": "Mozilla/5.0"
        })
        
        # Build cookie string like PHP does
        cookie_str_parts = []
        for name, value in cookies.items():
            cookie_str_parts.append(f"{name}={value}")
        cookie_str = "; ".join(cookie_str_parts)
        
        if cookie_str:
            request_session.headers.update({
                "Cookie": cookie_str
            })
        
        try:
            response = request_session.get(
                url,
                verify=False,
                allow_redirects=True,
                timeout=20
            )
            
            # Try to parse as JSON
            try:
                data = response.json()
                return data
            except:
                # Not JSON, return raw
                return {
                    "status": "RAW",
                    "body": response.text
                }
        
        except Exception as e:
            return {
                "status": "ERROR",
                "error": "request",
                "message": str(e)
            }
    
    def lookup(self, search_type, value):
        """ค้นหาข้อมูลลูกค้า"""
        # Validate input
        if not search_type or not value:
            return {
                "status": "error",
                "message": "ต้องระบุ type (phone|idcard) และ value"
            }
        
        # Build customer URL
        if search_type == "phone":
            url = f"https://sff-dealer.truecorp.co.th/profiles/customer/get?product-id-name=msisdn&product-id-number={quote(value)}"
        elif search_type == "idcard":
            url = f"https://sff-dealer.truecorp.co.th/profiles/customer/get?certificateid={quote(value)}"
        else:
            return {
                "status": "error",
                "message": "type ต้องเป็น phone หรือ idcard เท่านั้น"
            }
        
        # Get customer data
        customer_result = self.sff_request(url)
        
        # Extract id-number for product lookup
        id_number = None
        if isinstance(customer_result, dict):
            response_data = customer_result.get('response-data', {})
            if 'id-number' in response_data:
                id_number = response_data['id-number']
            elif search_type == "idcard":
                id_number = value
        
        # Get product data
        product_result = None
        if id_number:
            product_url = f"https://sff-dealer.truecorp.co.th/profiles/tmv/customer/get-product-by-idnumber?id-number={quote(id_number)}&customer-type=I%7CP"
            product_result = self.sff_request(product_url)
        
        # Combine results
        response = {
            "status": "success",
            "type": search_type,
            "value": value,
            "customer": customer_result
        }
        
        if product_result is not None:
            response["products"] = product_result
        
        return response


class AddressLookupApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ระบบค้นหาที่อยู่")
        self.root.geometry("1200x600")
        self.root.configure(bg="#f0f0f0")
        
        # Initialize SFF API
        self.sff_api = SFFAPI()
        
        # Store current data
        self.current_data = None
        
        self.setup_ui()
    
    def setup_ui(self):
        # Header
        header_frame = tk.Frame(self.root, bg="#d0d0d0", height=50)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(
            header_frame,
            text="ระบบค้นหาที่อยู่",
            font=("Tahoma", 14, "bold"),
            bg="#d0d0d0",
            fg="black"
        )
        title_label.pack(pady=12)
        
        # Search section
        search_frame = tk.Frame(self.root, bg="#f0f0f0", padx=10, pady=10)
        search_frame.pack(fill=tk.X)
        
        input_label = tk.Label(
            search_frame,
            text="เบอร์โทรศัพท์ (10 หลัก) หรือ หมายเลขบัตรประชาชน (13 หลัก):",
            font=("Tahoma", 10),
            bg="#f0f0f0",
            anchor="w"
        )
        input_label.pack(fill=tk.X, pady=(0, 5))
        
        input_button_frame = tk.Frame(search_frame, bg="#f0f0f0")
        input_button_frame.pack(fill=tk.X)
        
        self.search_entry = tk.Entry(
            input_button_frame,
            font=("Tahoma", 11),
            relief=tk.SUNKEN,
            borderwidth=2
        )
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=5)
        self.search_entry.bind("<Return>", lambda e: self.search())
        
        search_button = tk.Button(
            input_button_frame,
            text="ค้นหา",
            font=("Tahoma", 10),
            bg="#d0d0d0",
            fg="black",
            relief=tk.RAISED,
            borderwidth=2,
            padx=20,
            pady=5,
            command=self.search,
            cursor="hand2"
        )
        search_button.pack(side=tk.LEFT)
        
        # Result container - แนวนอน with scrollbar
        result_frame = tk.Frame(self.root, bg="#f0f0f0", padx=10, pady=10)
        result_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas with horizontal scrollbar
        canvas_frame = tk.Frame(result_frame, bg="#f0f0f0")
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # Canvas for horizontal scrolling
        self.result_canvas = tk.Canvas(
            canvas_frame,
            bg="#f0f0f0",
            highlightthickness=0
        )
        
        # Horizontal scrollbar
        h_scrollbar = ttk.Scrollbar(
            canvas_frame,
            orient=tk.HORIZONTAL,
            command=self.result_canvas.xview
        )
        
        # Container สำหรับผลลัพธ์ (เรียงซ้ายไปขวา)
        self.result_container = tk.Frame(
            self.result_canvas,
            bg="#f0f0f0"
        )
        
        # Configure canvas scrolling
        self.result_container.bind(
            "<Configure>",
            lambda e: self.result_canvas.configure(scrollregion=self.result_canvas.bbox("all"))
        )
        
        self.result_canvas.create_window((0, 0), window=self.result_container, anchor="nw")
        self.result_canvas.configure(xscrollcommand=h_scrollbar.set)
        
        # Pack canvas and scrollbar
        self.result_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Loading indicator (hidden by default)
        self.loading_frame = tk.Frame(result_frame, bg="#f0f0f0")
        self.loading_label = tk.Label(
            self.loading_frame,
            text="กำลังค้นหาข้อมูล...",
            font=("Tahoma", 11),
            bg="#f0f0f0",
            fg="#2c3e50"
        )
        self.loading_label.pack(pady=50)
        
        # Progress bar style
        style = ttk.Style()
        style.theme_use('default')
        style.configure("TProgressbar",
                       thickness=20,
                       troughcolor='#e0e0e0',
                       background='#3498db',
                       borderwidth=0)
        
        self.progress_bar = ttk.Progressbar(
            self.loading_frame,
            mode='indeterminate',
            style="TProgressbar",
            length=300
        )
        self.progress_bar.pack(pady=10)
        
        # Status bar
        status_frame = tk.Frame(self.root, bg="#d0d0d0", height=25)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(
            status_frame,
            text="พร้อมค้นหา",
            font=("Tahoma", 9),
            bg="#d0d0d0",
            fg="black",
            anchor="w",
            padx=10
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.Y)
    
    def create_info_panel(self, parent, title, data_dict):
        """สร้าง panel แสดงข้อมูล (ใช้ Text widget เพื่อให้ select ได้)"""
        # Frame สำหรับ panel
        panel_frame = tk.Frame(
            parent,
            bg="white",
            relief=tk.SUNKEN,
            borderwidth=2
        )
        panel_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        # Title
        title_label = tk.Label(
            panel_frame,
            text=title,
            font=("Tahoma", 10, "bold"),
            bg="#e0e0e0",
            fg="black",
            anchor="w",
            padx=5,
            pady=3
        )
        title_label.pack(fill=tk.X)
        
        # Text widget สำหรับแสดงข้อมูล (selectable)
        text_widget = tk.Text(
            panel_frame,
            font=("Tahoma", 9),
            bg="white",
            fg="black",
            relief=tk.FLAT,
            borderwidth=0,
            wrap=tk.WORD,
            padx=5,
            pady=5,
            height=20
        )
        text_widget.pack(fill=tk.BOTH, expand=True)
        
        # Insert data
        content_lines = []
        for key, value in data_dict.items():
            if value and value != "-" and str(value).strip():
                content_lines.append(f"{key}: {value}")
        
        if content_lines:
            text_widget.insert("1.0", "\n".join(content_lines))
        else:
            text_widget.insert("1.0", "ไม่มีข้อมูล")
        
        # Make read-only but allow selection and copy
        # Prevent editing but allow selection
        def prevent_edit(event):
            # Allow Ctrl+C, Ctrl+A, and arrow keys
            if event.state & 0x4:  # Ctrl key
                if event.keysym.lower() in ['c', 'a']:
                    return None
            if event.keysym in ['Left', 'Right', 'Up', 'Down', 'Home', 'End', 'Prior', 'Next']:
                return None
            # Allow selection with Shift
            if event.state & 0x1:  # Shift key
                return None
            # Block all other key presses
            return "break"
        
        text_widget.bind("<KeyPress>", prevent_edit)
        
        # Keep widget enabled for selection but prevent editing
        # Text widget is already enabled, just prevent typing
        
        return panel_frame
    
    def validate_input(self, value):
        """ตรวจสอบและระบุประเภทของข้อมูลที่ป้อน"""
        cleaned = re.sub(r'[^\d]', '', value)
        
        if len(cleaned) == 10:
            return "phone", cleaned
        elif len(cleaned) == 13:
            return "idcard", cleaned
        else:
            return None, None
    
    def extract_address(self, response_data):
        """ดึงข้อมูลที่อยู่จาก response"""
        address_info = {}
        
        try:
            customer_data = response_data.get("customer", {}).get("response-data", {})
            if "address-list" in customer_data:
                customer_addr = customer_data["address-list"].get("CUSTOMER_ADDRESS")
                if customer_addr:
                    address_info = {
                        "source": "CUSTOMER_ADDRESS",
                        "number": customer_addr.get("number", ""),
                        "moo": customer_addr.get("moo", ""),
                        "street": customer_addr.get("street", ""),
                        "soi": customer_addr.get("soi", ""),
                        "sub-district": customer_addr.get("sub-district", ""),
                        "district": customer_addr.get("district", ""),
                        "province": customer_addr.get("province", ""),
                        "zip": customer_addr.get("zip", ""),
                        "building-name": customer_addr.get("building-name", "")
                    }
        except:
            pass
        
        if not address_info:
            try:
                products_data = response_data.get("products", {}).get("response-data", {})
                customer = products_data.get("customer", {})
                installed_products = customer.get("installed-products", [])
                
                if installed_products and len(installed_products) > 0:
                    first_product = installed_products[0]
                    if "address-list" in first_product:
                        billing_addr = first_product["address-list"].get("BILLING_ADDRESS")
                        if billing_addr:
                            address_info = {
                                "source": "BILLING_ADDRESS",
                                "number": billing_addr.get("number", ""),
                                "moo": billing_addr.get("moo", ""),
                                "street": billing_addr.get("street", ""),
                                "soi": billing_addr.get("soi", ""),
                                "sub-district": billing_addr.get("sub-district", ""),
                                "district": billing_addr.get("district", ""),
                                "province": billing_addr.get("province", ""),
                                "zip": billing_addr.get("zip", ""),
                                "building-name": billing_addr.get("building-name", "")
                            }
            except:
                pass
        
        return address_info
    
    def display_results(self, response_data, address_info):
        """แสดงผลลัพธ์ในรูปแบบแถว (ซ้ายไปขวา)"""
        # Hide loading
        self.loading_frame.pack_forget()
        self.result_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # Clear previous results
        for widget in self.result_container.winfo_children():
            widget.destroy()
        
        customer_data = response_data.get("customer", {}).get("response-data", {})
        
        # ข้อมูลลูกค้า
        if customer_data:
            customer_info = {}
            
            # ข้อมูลพื้นฐาน
            if customer_data.get("title"):
                customer_info["คำนำหน้า"] = customer_data.get("title", "")
            if customer_data.get("firstname"):
                customer_info["ชื่อ"] = customer_data.get("firstname", "")
            if customer_data.get("lastname"):
                customer_info["นามสกุล"] = customer_data.get("lastname", "")
            if customer_data.get("gender"):
                gender_map = {"MALE": "ชาย", "FEMALE": "หญิง"}
                gender = customer_data.get("gender", "")
                customer_info["เพศ"] = gender_map.get(gender, gender)
            if customer_data.get("birthdate"):
                birthdate = customer_data.get("birthdate", "")
                # แปลงรูปแบบวันที่
                if "T" in birthdate:
                    birthdate = birthdate.split("T")[0]
                customer_info["วันเกิด"] = birthdate
            if customer_data.get("language"):
                customer_info["ภาษา"] = customer_data.get("language", "")
            
            # ข้อมูลบัตรประชาชน
            if customer_data.get("id-type"):
                id_type_map = {"I": "บัตรประชาชน"}
                id_type = customer_data.get("id-type", "")
                customer_info["ประเภทบัตร"] = id_type_map.get(id_type, id_type)
            if customer_data.get("id-number"):
                customer_info["เลขบัตรประชาชน"] = customer_data.get("id-number", "")
            if customer_data.get("id-expire-date"):
                expire_date = customer_data.get("id-expire-date", "")
                if "T" in expire_date:
                    expire_date = expire_date.split("T")[0]
                customer_info["วันหมดอายุบัตร"] = expire_date
            
            # ข้อมูลติดต่อ
            if customer_data.get("contact-number"):
                customer_info["เบอร์ติดต่อ"] = customer_data.get("contact-number", "")
            if customer_data.get("contact-mobile-number"):
                customer_info["เบอร์มือถือ"] = customer_data.get("contact-mobile-number", "")
            
            # ข้อมูลลูกค้าเพิ่มเติม
            if customer_data.get("customer-id"):
                customer_info["รหัสลูกค้า"] = customer_data.get("customer-id", "")
            if customer_data.get("customer-type"):
                customer_type_map = {"I": "บุคคล", "P": "นิติบุคคล"}
                ctype = customer_data.get("customer-type", "")
                customer_info["ประเภทลูกค้า"] = customer_type_map.get(ctype, ctype)
            if customer_data.get("customer-level"):
                customer_info["ระดับลูกค้า"] = customer_data.get("customer-level", "")
            if customer_data.get("customer-sublevel"):
                if customer_data.get("customer-sublevel") != "NONE":
                    customer_info["ระดับย่อย"] = customer_data.get("customer-sublevel", "")
            if customer_data.get("customer-sublevel-id"):
                customer_info["รหัสระดับย่อย"] = customer_data.get("customer-sublevel-id", "")
            
            # ข้อมูลสิทธิ์
            if "allow-use-current-priceplan" in customer_data:
                customer_info["อนุญาตใช้แพ็กเกจปัจจุบัน"] = "ใช่" if customer_data.get("allow-use-current-priceplan") else "ไม่"
            if "allow-swap-resource-type-esim" in customer_data:
                customer_info["อนุญาตเปลี่ยนเป็น eSIM"] = "ใช่" if customer_data.get("allow-swap-resource-type-esim") else "ไม่"
            
            if customer_info:
                self.create_info_panel(
                    self.result_container,
                    "ข้อมูลลูกค้า",
                    customer_info
                )
        
        # ข้อมูลที่อยู่
        if address_info:
            address_dict = {}
            if address_info.get("number"):
                address_dict["เลขที่"] = address_info.get("number", "")
            if address_info.get("moo") and address_info.get("moo") != "-":
                address_dict["หมู่"] = address_info.get("moo", "")
            if address_info.get("building-name") and address_info.get("building-name") != "-":
                address_dict["อาคาร"] = address_info.get("building-name", "")
            if address_info.get("street") and address_info.get("street") != "-":
                address_dict["ถนน"] = address_info.get("street", "")
            if address_info.get("soi") and address_info.get("soi") != "-":
                address_dict["ซอย"] = address_info.get("soi", "")
            if address_info.get("sub-district"):
                address_dict["ตำบล/แขวง"] = address_info.get("sub-district", "")
            if address_info.get("district"):
                address_dict["อำเภอ/เขต"] = address_info.get("district", "")
            if address_info.get("province"):
                address_dict["จังหวัด"] = address_info.get("province", "")
            if address_info.get("zip"):
                address_dict["รหัสไปรษณีย์"] = address_info.get("zip", "")
            
            if address_dict:
                self.create_info_panel(
                    self.result_container,
                    "ที่อยู่",
                    address_dict
                )
        
        # ข้อมูลผลิตภัณฑ์
        products_data = response_data.get("products", {}).get("response-data", {})
        if products_data:
            customer = products_data.get("customer", {})
            installed_products = customer.get("installed-products", [])
            
            if installed_products:
                for idx, product in enumerate(installed_products, 1):
                    product_info = {}
                    
                    # ข้อมูลผลิตภัณฑ์พื้นฐาน
                    if product.get("product-name"):
                        product_info["ชื่อผลิตภัณฑ์"] = product.get("product-name", "")
                    if product.get("product-description"):
                        product_info["รายละเอียด"] = product.get("product-description", "")
                    if product.get("product-id-name"):
                        product_info["ประเภท ID"] = product.get("product-id-name", "")
                    if product.get("product-id-number"):
                        product_info["เบอร์โทรศัพท์"] = product.get("product-id-number", "")
                    if product.get("product-status"):
                        product_info["สถานะ"] = product.get("product-status", "")
                    if product.get("mobile-servicetype"):
                        servicetype_map = {"PREPAID": "เติมเงิน", "POSTPAID": "รายเดือน"}
                        stype = product.get("mobile-servicetype", "")
                        product_info["ประเภทบริการ"] = servicetype_map.get(stype, stype)
                    
                    # ข้อมูลบัญชี
                    if product.get("account-category"):
                        acc_cat_map = {"I": "บุคคล", "P": "นิติบุคคล"}
                        acc_cat = product.get("account-category", "")
                        product_info["ประเภทบัญชี"] = acc_cat_map.get(acc_cat, acc_cat)
                    if product.get("account-sub-type"):
                        product_info["ประเภทย่อยบัญชี"] = product.get("account-sub-type", "")
                    if product.get("subscriber-id"):
                        product_info["รหัสสมาชิก"] = product.get("subscriber-id", "")
                    if product.get("ban"):
                        product_info["BAN"] = product.get("ban", "")
                    if product.get("ouId"):
                        product_info["OU ID"] = product.get("ouId", "")
                    
                    # ข้อมูลบริษัท
                    if product.get("company-code"):
                        product_info["รหัสบริษัท"] = product.get("company-code", "")
                    if product.get("company-name"):
                        product_info["ชื่อบริษัท"] = product.get("company-name", "")
                    if product.get("product-category"):
                        product_info["หมวดหมู่ผลิตภัณฑ์"] = product.get("product-category", "")
                    if product.get("product-type"):
                        product_info["ประเภทผลิตภัณฑ์"] = product.get("product-type", "")
                    if product.get("product-soc-code"):
                        product_info["รหัส SOC"] = product.get("product-soc-code", "")
                    
                    # ข้อมูลเพิ่มเติม
                    if product.get("has-splitcharge"):
                        product_info["มี Split Charge"] = "ใช่" if product.get("has-splitcharge") else "ไม่"
                    if product.get("is-childsim"):
                        product_info["เป็น Child SIM"] = "ใช่" if product.get("is-childsim") else "ไม่"
                    if product.get("is-softsuspend"):
                        product_info["ถูกระงับชั่วคราว"] = "ใช่" if product.get("is-softsuspend") else "ไม่"
                    
                    # ข้อมูลจาก product-properties
                    if product.get("product-properties"):
                        props = product.get("product-properties", {})
                        if props.get("ACTIVATED-DATE"):
                            product_info["วันที่เปิดใช้งาน"] = props.get("ACTIVATED-DATE", "")
                        if props.get("PRODUCT-STATUS-DATE"):
                            product_info["วันที่อัปเดตสถานะ"] = props.get("PRODUCT-STATUS-DATE", "")
                        if props.get("PRODUCT-STATUS-DESC"):
                            product_info["คำอธิบายสถานะ"] = props.get("PRODUCT-STATUS-DESC", "")
                        if props.get("PRODUCT-STATUS-CODE"):
                            product_info["รหัสสถานะ"] = props.get("PRODUCT-STATUS-CODE", "")
                        if props.get("REASON-CODE"):
                            product_info["รหัสเหตุผล"] = props.get("REASON-CODE", "")
                        if props.get("REASON-DESC"):
                            product_info["คำอธิบายเหตุผล"] = props.get("REASON-DESC", "")
                        if props.get("PRICEPLAN-RC"):
                            product_info["ราคาแพ็กเกจ"] = props.get("PRICEPLAN-RC", "")
                        if props.get("CUSTOMER-ID"):
                            product_info["รหัสลูกค้า (Product)"] = props.get("CUSTOMER-ID", "")
                    
                    if product_info:
                        self.create_info_panel(
                            self.result_container,
                            f"ผลิตภัณฑ์ที่ {idx}",
                            product_info
                        )
        
        # Update canvas scroll region after all widgets are added
        self.result_container.update_idletasks()
        self.result_canvas.configure(scrollregion=self.result_canvas.bbox("all"))
    
    def search(self):
        """ฟังก์ชันค้นหา"""
        value = self.search_entry.get().strip()
        
        if not value:
            messagebox.showwarning("คำเตือน", "กรุณากรอกเบอร์โทรศัพท์หรือหมายเลขบัตรประชาชน")
            return
        
        search_type, cleaned_value = self.validate_input(value)
        
        if not search_type:
            messagebox.showerror("ข้อผิดพลาด", "กรุณากรอกเบอร์โทรศัพท์ 10 หลัก หรือหมายเลขบัตรประชาชน 13 หลัก")
            return
        
        self.status_label.config(text="กำลังค้นหา...")
        
        # Show loading indicator
        self.result_canvas.pack_forget()
        self.loading_frame.pack(fill=tk.BOTH, expand=True)
        self.progress_bar.start(10)  # Start animation
        
        # Clear results
        for widget in self.result_container.winfo_children():
            widget.destroy()
        
        self.root.update()
        
        try:
            data = self.sff_api.lookup(search_type, cleaned_value)
            self.current_data = data
            
            # Stop loading
            self.progress_bar.stop()
            
            if data.get("status") == "error":
                error_msg = data.get("message", "เกิดข้อผิดพลาด")
                # Hide loading and show canvas
                self.loading_frame.pack_forget()
                self.result_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
                
                error_label = tk.Label(
                    self.result_container,
                    text=f"ข้อผิดพลาด: {error_msg}",
                    font=("Tahoma", 10),
                    bg="#f0f0f0",
                    fg="red"
                )
                error_label.pack(pady=20)
                self.status_label.config(text="ไม่พบข้อมูล")
                return
            
            customer = data.get("customer", {})
            if "fault" in customer:
                fault = customer.get("fault", {})
                error_msg = fault.get("message", "ไม่พบข้อมูล")
                # Hide loading and show canvas
                self.loading_frame.pack_forget()
                self.result_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
                
                error_label = tk.Label(
                    self.result_container,
                    text=f"ไม่พบข้อมูล\n\n{error_msg}",
                    font=("Tahoma", 10),
                    bg="#f0f0f0",
                    fg="red",
                    justify=tk.LEFT
                )
                error_label.pack(pady=20)
                self.status_label.config(text="ไม่พบข้อมูล")
                return
            
            address_info = self.extract_address(data)
            self.display_results(data, address_info)
            
            if address_info:
                self.status_label.config(text="ค้นหาสำเร็จ")
            else:
                self.status_label.config(text="พบข้อมูลแต่ไม่มีที่อยู่")
        
        except Exception as e:
            # Stop loading
            self.progress_bar.stop()
            self.loading_frame.pack_forget()
            self.result_canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
            
            error_label = tk.Label(
                self.result_container,
                text=f"เกิดข้อผิดพลาด: {str(e)}",
                font=("Tahoma", 10),
                bg="#f0f0f0",
                fg="red"
            )
            error_label.pack(pady=20)
            self.status_label.config(text="ข้อผิดพลาด")
            messagebox.showerror("ข้อผิดพลาด", f"เกิดข้อผิดพลาด: {str(e)}")


def main():
    root = tk.Tk()
    app = AddressLookupApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
