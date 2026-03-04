import sys
import os
import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QTextEdit, QFileDialog, QMessageBox, 
                             QFrame, QLineEdit, QFormLayout)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.exceptions import InvalidSignature
from cryptography import x509
from cryptography.x509.oid import NameOID

# --- XABARLAR UCHUN MAXSUS TINIQ OYNA ---
class ClearMessageBox(QMessageBox):
    def __init__(self, title, text, icon_type=QMessageBox.Information):
        super().__init__()
        self.setWindowTitle(title)
        self.setText(text)
        self.setIcon(icon_type)
        self.setStyleSheet("""
            QMessageBox { background-color: #0d1117; border: 2px solid #58a6ff; }
            QLabel { color: #ffffff; font-size: 15px; font-weight: bold; min-width: 400px; padding: 20px; }
            QPushButton { background-color: #238636; color: white; border-radius: 5px; padding: 10px 20px; font-weight: bold; }
        """)

# --- KRIPTOGRAFIK MOTOR ---
class CryptoWorker(QThread):
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, action, data=None):
        super().__init__()
        self.action = action
        self.data = data

    def run(self):
        try:
            if self.action == "generate":
                key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
                pub = key.public_key()
                priv_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
                pub_pem = pub.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
                self.finished.emit({"priv": priv_pem, "pub": pub_pem, "obj_priv": key, "obj_pub": pub})
            
            elif self.action == "sign":
                with open(self.data['path'], "rb") as f: content = f.read()
                sig = self.data['key'].sign(content, padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH), hashes.SHA256())
                with open(self.data['path'] + ".sig", "wb") as f: f.write(sig)
                self.finished.emit({"msg": f"Muvaffaqiyatli: {os.path.basename(self.data['path'])}.sig yaratildi."})
        except Exception as e: self.error.emit(str(e))

# --- ASOSIY ULTIMATE INTERFEYS ---
class EnterpriseSignatureApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SECURE SIGN | Enterprise Edition")
        self.resize(1100, 950)
        self.private_key = None
        self.public_key = None
        self.setup_ui()
        self.apply_style()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)

        # Sarlavha
        title = QLabel("SECURE SIGN SYSTEM")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 35px; color: #58a6ff; font-weight: 900; letter-spacing: 2px;")
        layout.addWidget(title)

        # 1-Bo'lim: Kalitlar
        card1 = QFrame(); card1.setObjectName("mainCard")
        l1 = QVBoxLayout(card1)
        l1.addWidget(QLabel("1. KRIPTOGRAFIK KALITLARNI BOSHQARISH"))
        btn_gen = QPushButton("YANGI RSA KALITLARINI YARATISH")
        btn_gen.clicked.connect(self.start_gen)
        l1.addWidget(btn_gen)
        
        h_k = QHBoxLayout()
        self.t_priv = QTextEdit(); self.t_priv.setPlaceholderText("Maxfiy kalit (Private Key)...")
        self.t_pub = QTextEdit(); self.t_pub.setPlaceholderText("Ommaviy kalit (Public Key)...")
        h_k.addWidget(self.t_priv); h_k.addWidget(self.t_pub)
        l1.addLayout(h_k); layout.addWidget(card1)

        # SERTIFIKAT BO'LIMI (O'ZGARTIRILDI)
        self.cert_card = QFrame(); self.cert_card.setObjectName("mainCard")
        self.cert_card.setVisible(False)
        cert_layout = QVBoxLayout(self.cert_card)
        cert_layout.addWidget(QLabel("Haqiqiy X.509 Sertifikat Ma'lumotlari"))
        
        form = QFormLayout()
        self.ent_name = QLineEdit(); self.ent_name.setPlaceholderText("Tashkilot nomi (masalan: SamTUIT)")
        self.ent_domain = QLineEdit(); self.ent_domain.setPlaceholderText("Domen yoki Ism (masalan: samtuit.uz)")
        self.ent_country = QLineEdit(); self.ent_country.setPlaceholderText("Davlat kodi (masalan: UZ)")
        
        form.addRow("Tashkilot:", self.ent_name)
        form.addRow("Domen/Ism:", self.ent_domain)
        form.addRow("Davlat (2 ta harf):", self.ent_country)
        cert_layout.addLayout(form)
        
        btn_save_cert = QPushButton("RASMIY SERTIFIKATNI GENERATSIYA QILISH (.crt)")
        btn_save_cert.clicked.connect(self.generate_real_certificate)
        cert_layout.addWidget(btn_save_cert)
        layout.addWidget(self.cert_card)

        # 2-Bo'lim: Amallar
        h_a = QHBoxLayout()
        c2 = QFrame(); c2.setObjectName("mainCard")
        l2 = QVBoxLayout(c2); l2.addWidget(QLabel("2. IMZOLASH MARKAZI"))
        b_s = QPushButton("FAYLNI IMZOLASH"); b_s.setObjectName("blueBtn")
        b_s.clicked.connect(self.start_sign); l2.addWidget(b_s)
        h_a.addWidget(c2)
        
        c_cert = QFrame(); c_cert.setObjectName("mainCard")
        l_cert = QVBoxLayout(c_cert); l_cert.addWidget(QLabel("3. SERTIFIKAT XIZMATI"))
        b_cert = QPushButton("SERTIFIKAT YARATISH"); b_cert.setObjectName("orangeBtn")
        b_cert.clicked.connect(self.toggle_cert_view); l_cert.addWidget(b_cert)
        h_a.addWidget(c_cert)

        c3 = QFrame(); c3.setObjectName("mainCard")
        l3 = QVBoxLayout(c3); l3.addWidget(QLabel("4. VERIFIKATSIYA MARKAZI"))
        b_v = QPushButton("IMZONI TEKSHIRISH"); b_v.setObjectName("purpleBtn")
        b_v.clicked.connect(self.start_verify); l3.addWidget(b_v)
        h_a.addWidget(c3)
        
        layout.addLayout(h_a)

    def apply_style(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #010409; }
            #mainCard { background-color: #0d1117; border: 2px solid #30363d; border-radius: 20px; padding: 20px; }
            QLabel { color: #f0f6fc; font-size: 14px; font-weight: bold; text-transform: uppercase; }
            QLineEdit { background-color: #161b22; color: white; border: 1px solid #30363d; padding: 10px; border-radius: 5px; }
            QTextEdit { background-color: #161b22; color: #7ee787; border: 1px solid #30363d; border-radius: 10px; font-family: 'Consolas'; font-size: 12px; }
            QPushButton { background-color: #238636; color: white; border-radius: 12px; padding: 15px; font-weight: 900; font-size: 13px; border: none; }
            QPushButton:hover { background-color: #2ea043; }
            #blueBtn { background-color: #1f6feb; } #blueBtn:hover { background-color: #388bfd; }
            #purpleBtn { background-color: #8957e5; } #purpleBtn:hover { background-color: #a371f7; }
            #orangeBtn { background-color: #d29922; } #orangeBtn:hover { background-color: #e3b341; }
        """)

    def toggle_cert_view(self):
        self.cert_card.setVisible(not self.cert_card.isVisible())

    def generate_real_certificate(self):
        # Haqiqiy X.509 Sertifikatini generatsiya qilish
        if not self.private_key:
            ClearMessageBox("XATO", "Avval 1-bo'limda RSA kalitlarni yarating!", QMessageBox.Warning).exec_()
            return

        name = self.ent_name.text()
        domain = self.ent_domain.text()
        country = self.ent_country.text()

        if not name or not domain or len(country) != 2:
            ClearMessageBox("XATO", "Iltimos, barcha maydonlarni to'g'ri to'ldiring (Davlat kodi 2 ta harf bo'lsin)!", QMessageBox.Warning).exec_()
            return

        try:
            # Sertifikat subyekti
            subject = issuer = x509.Name([
                x509.NameAttribute(NameOID.COUNTRY_NAME, country),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, name),
                x509.NameAttribute(NameOID.COMMON_NAME, domain),
            ])

            # Sertifikatni qurish
            cert = x509.CertificateBuilder().subject_name(
                subject
            ).issuer_name(
                issuer
            ).public_key(
                self.public_key
            ).serial_number(
                x509.random_serial_number()
            ).not_valid_before(
                datetime.datetime.utcnow()
            ).not_valid_after(
                datetime.datetime.utcnow() + datetime.timedelta(days=365) # 1 yil amal qiladi
            ).sign(self.private_key, hashes.SHA256())

            # Faylni saqlash
            save_dir = QFileDialog.getExistingDirectory(self, "Sertifikatni saqlash uchun papkani tanlang")
            if save_dir:
                cert_path = os.path.join(save_dir, f"{domain}.crt")
                key_path = os.path.join(save_dir, f"{domain}.key")

                with open(cert_path, "wb") as f:
                    f.write(cert.public_bytes(serialization.Encoding.PEM))
                
                with open(key_path, "wb") as f:
                    f.write(self.private_key.private_bytes(
                        encoding=serialization.Encoding.PEM,
                        format=serialization.PrivateFormat.TraditionalOpenSSL,
                        encryption_algorithm=serialization.NoEncryption()
                    ))

                ClearMessageBox("MUVAFFAQIYAT", f"Haqiqiy sertifikat (.crt) va kalit (.key) yaratildi!\nManzil: {save_dir}").exec_()

        except Exception as e:
            ClearMessageBox("XATO", f"Xatolik yuz berdi: {str(e)}", QMessageBox.Critical).exec_()

    def start_gen(self):
        self.worker = CryptoWorker("generate")
        self.worker.finished.connect(self.on_gen_done)
        self.worker.start()

    def on_gen_done(self, res):
        self.t_priv.setText(res['priv']); self.t_pub.setText(res['pub'])
        self.private_key = res['obj_priv']; self.public_key = res['obj_pub']
        ClearMessageBox("TAYYOR", "Yangi kriptografik kalitlar yaratildi!").exec_()

    def start_sign(self):
        if not self.private_key: 
            ClearMessageBox("XATO", "Avval kalitlarni yarating!", QMessageBox.Warning).exec_()
            return
        path, _ = QFileDialog.getOpenFileName(self, "Imzolash uchun fayl")
        if path:
            self.worker = CryptoWorker("sign", {"path": path, "key": self.private_key})
            self.worker.finished.connect(lambda r: ClearMessageBox("MUVAFFAQIYAT", r['msg']).exec_())
            self.worker.start()

    def start_verify(self):
        if not self.public_key: 
            ClearMessageBox("XATO", "Ommaviy kalit mavjud emas!", QMessageBox.Warning).exec_()
            return
        f, _ = QFileDialog.getOpenFileName(self, "Asl faylni tanlang")
        s, _ = QFileDialog.getOpenFileName(self, "Imzo (.sig) faylini tanlang")
        if f and s:
            try:
                with open(f, "rb") as fd: d = fd.read()
                with open(s, "rb") as sd: sig = sd.read()
                self.public_key.verify(sig, d, padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH), hashes.SHA256())
                ClearMessageBox("NATIJA", "✅ IMZO HAQIQIY! Fayl o'zgarmagan.", QMessageBox.Information).exec_()
            except InvalidSignature:
                ClearMessageBox("DIQQAT", "❌ IMZO SOXTA! Fayl xavf ostida.", QMessageBox.Critical).exec_()
            except Exception as e:
                ClearMessageBox("XATO", str(e), QMessageBox.Critical).exec_()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    ex = EnterpriseSignatureApp()
    ex.show()
    sys.exit(app.exec_())
