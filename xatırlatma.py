import gspread
from oauth2client.service_account import ServiceAccountCredentials
from twilio.rest import Client
from datetime import datetime, timedelta
import json

print("⏰ Xatırlatma botu başladı...", flush=True)

# Konfiqurasiyanı oxu
with open('credentials.json', 'r') as f:
    config = json.load(f)

# Google Sheets
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
gs_client = gspread.authorize(creds)

# Twilio
TWILIO_ACCOUNT_SID = config['twilio_sid']
TWILIO_AUTH_TOKEN = config['twilio_token']
TWILIO_WHATSAPP_NUMBER = config['twilio_number']

# Salon
SALON_UNVAN = config['salon_unvan']

def gonder_xatirlatma():
    """Sabah üçün xatırlatma göndər"""
    try:
        # Qeydiyyatları oxu
        qeydiyyatlar_sheet = gs_client.open("Beauty_Salon_Bot").worksheet("Qeydiyyatlar")
        qeydiyyatlar = qeydiyyatlar_sheet.get_all_records()
        
        # Sabahki tarix
        sabah = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        
        print(f"📅 Sabahki tarix: {sabah}", flush=True)
        
        # Sabahki qeydiyyatları tap
        sabah_qeydler = [q for q in qeydiyyatlar 
                         if q.get('tarix') == sabah 
                         and q.get('status') == 'tesdiqlenib']
        
        print(f"📊 {len(sabah_qeydler)} qeydiyyat tapıldı", flush=True)
        
        # Ustalar
        ustalar_sheet = gs_client.open("Beauty_Salon_Bot").sheet1
        ustalar = ustalar_sheet.get_all_records()
        
        # Hər qeydiyyat üçün xatırlatma göndər
        for qeyd in sabah_qeydler:
            try:
                # Usta məlumatını tap
                usta_id = qeyd.get('usta_id')
                usta_ad = 'Usta'
                
                for usta in ustalar:
                    if str(usta.get('usta_id')) == str(usta_id):
                        usta_ad = usta.get('ad', 'Usta')
                        break
                
                telefon = qeyd.get('telefon')
                if not telefon.startswith('whatsapp:'):
                    telefon = f"whatsapp:{telefon}"
                
                mesaj = f"""
╔═══════════════════════════╗
║  ⏰ XATIRLATMA ⏰         ║
╚═══════════════════════════╝

Hörmətli *{qeyd.get('musteri_ad')}*!

Sabah qeydiyyatınız var:

━━━━━━━━━━━━━━━━━━━━
📅 Tarix: {qeyd.get('tarix')}
⏰ Saat: {qeyd.get('saat')}
━━━━━━━━━━━━━━━━━━━━
💇 Xidmət: {qeyd.get('xidmet')}
👩‍🦰 Usta: {usta_ad}
━━━━━━━━━━━━━━━━━━━━
📍 Ünvan: {SALON_UNVAN}
━━━━━━━━━━━━━━━━━━━━

⚠️ Ləğv etmək: *legv et* yazın

🌸 Sizi gözləyirik!
"""
                
                # Mesaj göndər
                twilio_client.messages.create(
                    body=mesaj,
                    from_=TWILIO_WHATSAPP_NUMBER,
                    to=telefon
                )
                
                print(f"✅ Xatırlatma göndərildi: {qeyd.get('musteri_ad')}", flush=True)
                
            except Exception as e:
                print(f"❌ Xəta ({qeyd.get('musteri_ad')}): {e}", flush=True)
        
        print(f"\n✅ Xatırlatma prosesi tamamlandı!", flush=True)
        
    except Exception as e:
        print(f"❌ Ümumi xəta: {e}", flush=True)
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    print("="*60, flush=True)
    print("⏰ XATIRLATMA BOTU", flush=True)
    print("="*60, flush=True)
    
    gonder_xatirlatma()
    
    print("\n🎉 Bitdi!", flush=True)