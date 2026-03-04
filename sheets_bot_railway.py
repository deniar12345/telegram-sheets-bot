#!/usr/bin/env python3
"""
Telegram Bot untuk PT ADINATA GRAHA RAYA
Integrasi dengan Google Sheets untuk tracking bongkar truk
VERSI RAILWAY - Baca dari Environment Variables
"""

import logging
import os
import io
import json
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import gspread
from google.oauth2.service_account import Credentials
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

# ========== KONFIGURASI DARI ENVIRONMENT VARIABLES ==========
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
SPREADSHEET_ID = "1vAziFJo_2JN9wuhlfsF3kKQ_ibTaD3ScPSWOrkQEBwE"
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

# ========== SETUP LOGGING ==========
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ========== GOOGLE SHEETS SETUP ==========
def get_sheets_client():
    """Initialize Google Sheets client dari env variable"""
    creds_json = os.getenv('GOOGLE_CREDENTIALS')
    if not creds_json:
        raise ValueError("GOOGLE_CREDENTIALS environment variable not set!")
    
    creds_dict = json.loads(creds_json)
    creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
    return gspread.authorize(creds)

def get_spreadsheet():
    """Get spreadsheet by ID"""
    client = get_sheets_client()
    return client.open_by_key(SPREADSHEET_ID)

# ========== COMMAND HANDLERS ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command"""
    welcome_text = """
🚚 **PT ADINATA GRAHA RAYA - Bot Tracking Bongkar**

Commands:
/bongkar [tanggal] [no_surat] [project] [plat] [p] [l] [t] [supplier]
  → Input data bongkar baru
  
/edit [row] [kolom] [value]
  → Edit data existing
  
/lihat [jumlah]
  → Lihat data terakhir (default: 5)
  
/cetak [no_surat]
  → Generate PDF Surat Bongkar
  
/truk_baru [plat] [p] [l] [t] [supplier]
  → Tambah data truk master
  
/lihat_truk
  → Lihat master data truk

Contoh:
`/bongkar 05/03/2026 001 Proyek-A B1234CD 500 200 150 PT_Supplier`
"""
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def input_bongkar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Input data bongkar truk"""
    try:
        if len(context.args) < 8:
            await update.message.reply_text(
                "❌ Format salah!\n"
                "Penggunaan: /bongkar [tanggal] [no_surat] [project] [plat] [p] [l] [t] [supplier]\n"
                "Contoh: /bongkar 05/03/2026 001 Proyek-A B1234CD 500 200 150 PT_Supplier"
            )
            return
        
        tanggal = context.args[0]
        no_surat = context.args[1]
        project = context.args[2]
        plat = context.args[3]
        p = context.args[4]
        l = context.args[5]
        t = context.args[6]
        supplier = " ".join(context.args[7:])
        
        # Hitung volume
        try:
            volume = (float(p) * float(l) * float(t)) / 1000000
        except:
            volume = "Manual"
        
        # Simpan ke sheet
        spreadsheet = get_spreadsheet()
        sheet = spreadsheet.worksheet("Input Bongkaran Truk")
        sheet.append_row([
            tanggal, no_surat, project, plat, p, l, t, str(volume), supplier,
            datetime.now().strftime("%H:%M")
        ])
        await update.message.reply_text(
            f"✅ **Data tersimpan!**\n\n"
            f"📅 Tanggal: {tanggal}\n"
            f"📝 No Surat: {no_surat}\n"
            f"🏗️ Project: {project}\n"
            f"🚛 Plat: {plat}\n"
            f"📐 Dimensi: {p}×{l}×{t} cm\n"
            f"📦 Volume: {volume} m³\n"
            f"🏢 Supplier: {supplier}"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def edit_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Edit data existing"""
    try:
        if len(context.args) < 3:
            await update.message.reply_text(
                "❌ Format: /edit [row] [kolom] [value]\n"
                "Kolom: Tanggal, No_Surat, Project, Plat, P, L, T, Volume, Supplier"
            )
            return
        
        row = int(context.args[0])
        col_name = context.args[1].upper()
        value = " ".join(context.args[2:])
        
        col_map = {
            'TANGGAL': 1, 'NO_SURAT': 2, 'PROJECT': 3, 'PLAT': 4,
            'P': 5, 'L': 6, 'T': 7, 'VOLUME': 8, 'SUPPLIER': 9
        }
        col = col_map.get(col_name, 1)
        
        spreadsheet = get_spreadsheet()
        sheet = spreadsheet.worksheet("Input Bongkaran Truk")
        sheet.update_cell(row, col, value)
        
        await update.message.reply_text(f"✅ Baris {row}, kolom {col_name} diupdate: {value}")
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def lihat_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lihat data terakhir"""
    try:
        jumlah = int(context.args[0]) if context.args else 5
        
        spreadsheet = get_spreadsheet()
        sheet = spreadsheet.worksheet("Input Bongkaran Truk")
        data = sheet.get_all_values()
        
        if len(data) <= 1:
            await update.message.reply_text("📭 Data kosong")
            return
        
        headers = data[0]
        rows = data[-jumlah:] if len(data) > jumlah else data[1:]
        
        output = f"📊 **Data {len(rows)} Terakhir:**\n\n"
        for i, row in enumerate(rows, start=len(data)-len(rows)+1):
            output += f"**Baris {i}:**\n"
            for j, val in enumerate(row[:9]):
                output += f"  {headers[j]}: {val}\n"
            output += "\n"
        
        await update.message.reply_text(output, parse_mode='Markdown')
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def cetak_surat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Generate PDF Surat Bongkar"""
    try:
        if not context.args:
            await update.message.reply_text("❌ Format: /cetak [no_surat]")
            return
        
        no_surat = context.args[0]
        
        spreadsheet = get_spreadsheet()
        sheet = spreadsheet.worksheet("Input Bongkaran Truk")
        data = sheet.get_all_values()
        
        target_row = None
        for row in data[1:]:
            if row[1] == no_surat:
                target_row = row
                break
        
        if not target_row:
            await update.message.reply_text(f"❌ No Surat {no_surat} tidak ditemukan")
            return
        
        # Generate PDF
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        
        elements = []
        elements.append(Paragraph("PT ADINATA GRAHA RAYA", styles['Title']))
        elements.append(Paragraph("SURAT BONGKAR", styles['Title']))
        elements.append(Spacer(1, 20))
        
        data_table = [
            ['No. Surat', target_row[1]],
            ['Tanggal', target_row[0]],
            ['Project', target_row[2]],
            ['Plat Nomor', target_row[3]],
            ['P (cm)', target_row[4]],
            ['L (cm)', target_row[5]],
            ['T (cm)', target_row[6]]
    , 
    ['Volume (m³)', target_row[7]],
            ['Supplier', target_row[8]],
        ]
        
        table = Table(data_table, colWidths=[150, 300])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.grey),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        elements.append(table)
        doc.build(elements)
        
        pdf_buffer.seek(0)
        
        await update.message.reply_document(
            document=pdf_buffer,
            filename=f"Surat_Bongkar_{no_surat}.pdf",
            caption=f"📄 Surat Bongkar No: {no_surat}"
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def tambah_truk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tambah master data truk"""
    try:
        if len(context.args) < 5:
            await update.message.reply_text("❌ Format: /truk_baru [plat] [p] [l] [t] [supplier]")
            return
        
        plat = context.args[0]
        p = context.args[1]
        l = context.args[2]
        t = context.args[3]
        supplier = " ".join(context.args[4:])
        
        spreadsheet = get_spreadsheet()
        sheet = spreadsheet.worksheet("Input Data Ukuran Truk")
        
        data = sheet.get_all_values()
        no_urut = len(data)
        
        sheet.append_row([no_urut, plat, p, l, t, supplier])
        
        await update.message.reply_text(f"✅ Truk {plat} berhasil ditambahkan!")
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

async def lihat_truk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lihat master data truk"""
    try:
        spreadsheet = get_spreadsheet()
        sheet = spreadsheet.worksheet("Input Data Ukuran Truk")
        data = sheet.get_all_values()
        
        if len(data) <= 1:
            await update.message.reply_text("📭 Data truk kosong")
            return
        
        output = "🚛 **Master Data Truk:**\n\n"
        for row in data[1:]:
            output += f"**{row[1]}** - {row[5]}\n"
            output += f"  Ukuran: {row[2]}×{row[3]}×{row[4]} cm\n\n"
        
        await update.message.reply_text(output, parse_mode='Markdown')
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")

# ========== MAIN ==========
def main():
    if not TELEGRAM_TOKEN:
        print("❌ TELEGRAM_TOKEN environment variable not set!")
        return
    
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("bongkar", input_bongkar))
    application.add_handler(CommandHandler("edit", edit_data))
    application.add_handler(CommandHandler("lihat", lihat_data))
    application.add_handler(CommandHandler("cetak", cetak_surat))
    application.add_handler(CommandHandler("truk_baru", tambah_truk))
    application.add_handler(CommandHandler("lihat_truk", lihat_truk))
    
    print("🤖 Bot berjalan...")
    application.run_polling()

if __name__ == "__main__":
    main()