import sys
print("🚀 Bot başladı...", flush=True)

import gspread
from oauth2client.service_account import ServiceAccountCredentials
from flask import Flask, request
from twilio.rest import Client
from datetime import datetime, timedelta
import re

scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
gs_client = gspread.authorize(creds)
print("✅ Google Sheets qoşuldu", flush=True)

TWILIO_ACCOUNT_SID = ''
TWILIO_AUTH_TOKEN = ''
TWILIO_WHATSAPP_NUMBER = 'whatsapp:'
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

SALON_UNVAN = "Nizami küç. 203, Bakı"
SALON_TELEFON = ""
ADMIN_TELEFON = ''

# Usta telefonları
USTA_TELEFONLARI = {
    'Səbinə xanım': 'salon unvan ',
    'Leyla xanım': 'salon unvan',
    'Elnarə xanım': 'salon unvan'
}

app = Flask(__name__)
user_sessions = {}

def temizle_telefon(telefon):
    return re.sub(r'[\s\-\(\)whatsapp:]', '', telefon)

def ana_menyu():
    return ("┏━━━━━━━━━━━━━━━━━━━━━━┓\n"
            "┃  🌸 ESLINA BEAUTY  ┃\n"
            "┗━━━━━━━━━━━━━━━━━━━━━━┛\n\n"
            "1️⃣ Xidmətlər\n"
            "2️⃣ Qeydiyyatlarım\n"
            "3️⃣ Ünvan\n"
            "4️⃣ Əlaqə\n\n"
            "Nömrə yazın 🌸")

def saatlar_goster(usta_ish_saati):
    """Ustanın iş saatlarına görə bütün saatları göstər"""
    try:
        # Məs: "09:00-18:00"
        parts = usta_ish_saati.split('-')
        baslangic = parts[0].strip()
        bitis = parts[1].strip() if len(parts) > 1 else "18:00"
        
        baslangic_saat = int(baslangic.split(':')[0])
        bitis_saat = int(bitis.split(':')[0])
        
        saatlar = []
        for saat in range(baslangic_saat, bitis_saat):
            saatlar.append(f"{saat:02d}:00")
        
        return saatlar
    except:
        # Default saatlar
        return ["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00", "18:00"]

def usta_panel_goster(usta_adi):
    """Usta üçün günün qeydiyyatlarını göstər"""
    try:
        qeyd_sheet = gs_client.open("Beauty_Salon_Bot").worksheet("Qeydiyyatlar")
        qeydler = qeyd_sheet.get_all_records()
        
        # Bu gün
        bu_gun = datetime.now().strftime('%Y-%m-%d')
        
        # Bu ustanın bu günkü qeydləri
        menim_qeydler = [q for q in qeydler 
                         if q.get('usta_adi') == usta_adi 
                         and q.get('tarix') == bu_gun 
                         and q.get('status') == 'tesdiqlenib']
        
        # Saata görə qrupla
        saat_qruplari = {}
        for qeyd in menim_qeydler:
            saat = qeyd.get('saat')
            if saat not in saat_qruplari:
                saat_qruplari[saat] = []
            saat_qruplari[saat].append(qeyd)
        
        response = f"📊 {usta_adi.upper()} - BU GÜN\n\n"
        response += f"📅 {bu_gun}\n"
        response += f"━━━━━━━━━━━━━━━━━━\n\n"
        
        if saat_qruplari:
            # Saata görə sırala
            for saat in sorted(saat_qruplari.keys()):
                musterilar = saat_qruplari[saat]
                say = len(musterilar)
                
                # Emoji (çoxluğa görə)
                if say >= 4:
                    emoji = "🔥"
                elif say >= 2:
                    emoji = "⚡"
                else:
                    emoji = "✅"
                
                response += f"{emoji} *{saat}* ({say} müştəri)\n\n"
                
                for i, m in enumerate(musterilar, 1):
                    response += f"   {i}. {m.get('mushtri_ad', 'N/A')}\n"
                    response += f"      💇 {m.get('xidmet', 'N/A')}\n"
                    response += f"      📱 {m.get('telefon', 'N/A')}\n\n"
                
                response += f"━━━━━━━━━━━━━━━━━━\n\n"
            
            response += f"📊 Ümumi: {len(menim_qeydler)} qeydiyyat"
        else:
            response += "📭 Qeydiyyat yoxdur"
        
        return response
    
    except Exception as e:
        print(f"❌ Panel xətası: {e}", flush=True)
        return "❌ Xəta"

@app.route('/whatsapp', methods=['POST'])
def whatsapp_webhook():
    print("\n" + "="*60, flush=True)
    
    try:
        incoming_msg = request.values.get('Body', '').strip()
        from_number = request.values.get('From', '')
        print(f"📱 {from_number}: {incoming_msg}", flush=True)
        
        if from_number not in user_sessions:
            user_sessions[from_number] = {}
        
        session = user_sessions[from_number]
        response = ""
        
        # ============================================
        # ADMIN PANELİ
        # ============================================
        if incoming_msg.lower() == 'admin' and from_number == ADMIN_TELEFON:
            try:
                qeyd_sheet = gs_client.open("Beauty_Salon_Bot").worksheet("Qeydiyyatlar")
                qeydler = qeyd_sheet.get_all_records()
                
                # Bu gün
                bu_gun = datetime.now().strftime('%Y-%m-%d')
                bu_gun_qeydler = [q for q in qeydler if q.get('tarix') == bu_gun and q.get('status') == 'tesdiqlenib']
                
                # Bu həftə
                heftenin_bashi = (datetime.now() - timedelta(days=datetime.now().weekday())).strftime('%Y-%m-%d')
                hefte_qeydler = [q for q in qeydler if q.get('tarix') >= heftenin_bashi and q.get('status') == 'tesdiqlenib']
                
                # Bu ay
                ayin_bashi = datetime.now().replace(day=1).strftime('%Y-%m-%d')
                ay_qeydler = [q for q in qeydler if q.get('tarix') >= ayin_bashi and q.get('status') == 'tesdiqlenib']
                
                # Usta statistikası
                usta_stats = {}
                for q in hefte_qeydler:
                    usta = q.get('usta_adi', 'N/A')
                    if usta not in usta_stats:
                        usta_stats[usta] = 0
                    usta_stats[usta] += 1
                
                # Ən populyar xidmət
                xidmet_stats = {}
                for q in hefte_qeydler:
                    xidmet = q.get('xidmet', 'N/A')
                    if xidmet not in xidmet_stats:
                        xidmet_stats[xidmet] = 0
                    xidmet_stats[xidmet] += 1
                
                en_populyar = max(xidmet_stats, key=xidmet_stats.get) if xidmet_stats else "N/A"
                
                # Gəlir hesabla
                sheet = gs_client.open("Beauty_Salon_Bot").sheet1
                ustalar = [{k.strip(): v for k, v in u.items()} for u in sheet.get_all_records()]
                
                hefte_gelir = 0
                ay_gelir = 0
                
                for q in hefte_qeydler:
                    for u in ustalar:
                        if u.get('xidmet') == q.get('xidmet'):
                            hefte_gelir += int(u.get('qiymet', 0))
                            break
                
                for q in ay_qeydler:
                    for u in ustalar:
                        if u.get('xidmet') == q.get('xidmet'):
                            ay_gelir += int(u.get('qiymet', 0))
                            break
                
                response = "👑 ADMIN PANEL\n\n"
                response += "━━━━━━━━━━━━━━━━━━\n"
                response += "📊 STATİSTİKA\n"
                response += "━━━━━━━━━━━━━━━━━━\n\n"
                
                response += f"📅 *Bu gün:* {len(bu_gun_qeydler)} qeydiyyat\n"
                response += f"📈 *Bu həftə:* {len(hefte_qeydler)} qeydiyyat\n"
                response += f"📆 *Bu ay:* {len(ay_qeydler)} qeydiyyat\n"
                response += f"📋 *Ümumi:* {len(qeydler)} qeydiyyat\n\n"
                
                response += "━━━━━━━━━━━━━━━━━━\n"
                response += "💰 GƏLİR\n"
                response += "━━━━━━━━━━━━━━━━━━\n\n"
                response += f"💵 *Bu həftə:* {hefte_gelir} AZN\n"
                response += f"💰 *Bu ay:* {ay_gelir} AZN\n\n"
                
                response += "━━━━━━━━━━━━━━━━━━\n"
                response += "👥 USTALAR (bu həftə)\n"
                response += "━━━━━━━━━━━━━━━━━━\n\n"
                
                for usta, say in sorted(usta_stats.items(), key=lambda x: x[1], reverse=True):
                    response += f"👩‍🦰 {usta}: {say} müştəri\n"
                
                response += f"\n━━━━━━━━━━━━━━━━━━\n"
                response += f"🏆 Ən populyar: {en_populyar}\n"
                response += f"━━━━━━━━━━━━━━━━━━\n\n"
                
                # Bu günkü detallı siyahı
                if bu_gun_qeydler:
                    response += "⏰ BU GÜNKÜ QEYDİYYATLAR:\n\n"
                    
                    # Saata görə qrupla
                    saat_qruplari = {}
                    for q in bu_gun_qeydler:
                        saat = q.get('saat')
                        if saat not in saat_qruplari:
                            saat_qruplari[saat] = []
                        saat_qruplari[saat].append(q)
                    
                    for saat in sorted(saat_qruplari.keys()):
                        musterilar = saat_qruplari[saat]
                        response += f"🕐 {saat} ({len(musterilar)} müştəri)\n"
                        for m in musterilar:
                            response += f"   • {m.get('mushtri_ad')} - {m.get('usta_adi')}\n"
                        response += "\n"
                
                response += "🌸 Eslina Beauty Spa"
                
            except Exception as e:
                print(f"❌ Admin panel xətası: {e}", flush=True)
                import traceback
                traceback.print_exc()
                response = "❌ Xəta"
        
        # ============================================
        # USTA PANELİ
        # ============================================
        elif incoming_msg.lower() == 'panel':
            usta_adi = None
            for ad, tel in USTA_TELEFONLARI.items():
                if tel == from_number:
                    usta_adi = ad
                    break
            
            if usta_adi:
                response = usta_panel_goster(usta_adi)
            else:
                response = "❌ Siz usta deyilsiniz"
        
        # ============================================
        # TELEFON TƏSDİQİ
        # ============================================
        elif session.get('adim') == 'telefon_gozleyir':
            if incoming_msg.lower() in ['tesdiq', 'təsdiq', 'ok', 'bəli', 'yes']:
                try:
                    qeyd_sheet = gs_client.open("Beauty_Salon_Bot").worksheet("Qeydiyyatlar")
                    qeydler = qeyd_sheet.get_all_records()
                    yeni_id = len(qeydler) + 1
                    
                    usta = session['secilen_usta']
                    tarix = session['secilen_tarix']
                    saat = session['secilen_saat']
                    ad = session['musteri_adi']
                    telefon = session['telefon']
                    
                    # Qeydiyyatlar cədvəlinə əlavə et
                    qeyd_sheet.append_row([
                        yeni_id, ad, telefon, usta.get('usta_id'),
                        tarix, saat, usta.get('xidmet'),
                        'tesdiqlenib', usta.get('ad')
                    ])
                    
                    print(f"✅ Qeydiyyat: {ad} - {tarix} {saat}", flush=True)
                    
                    # Eyni saatda neçə müştəri var?
                    eyni_saatdakılar = [q for q in qeydler 
                                        if q.get('usta_adi') == usta.get('ad') 
                                        and q.get('tarix') == tarix 
                                        and q.get('saat') == saat
                                        and q.get('status') == 'tesdiqlenib']
                    
                    sira = len(eyni_saatdakılar) + 1
                    
                    response = f"✅ TAMAMLANDI! 🎉\n\n"
                    response += f"━━━━━━━━━━━━━━━━━━\n"
                    response += f"👤 {ad}\n"
                    response += f"📱 {telefon}\n\n"
                    response += f"💇 {usta.get('xidmet')}\n"
                    response += f"👩‍🦰 {usta.get('ad')}\n"
                    response += f"💰 {usta.get('qiymet')} AZN\n\n"
                    response += f"📅 {tarix}\n"
                    response += f"⏰ {saat}\n"
                    
                    if sira > 1:
                        response += f"🔢 Sıra: {sira}-ci müştəri\n"
                    
                    response += f"━━━━━━━━━━━━━━━━━━\n\n"
                    response += f"📍 {SALON_UNVAN}\n"
                    response += f"☎️ {SALON_TELEFON}\n\n"
                    response += f"🌸 Görüşənədək!"
                    
                    session.clear()
                except Exception as e:
                    print(f"❌ Qeydiyyat xətası: {e}", flush=True)
                    import traceback
                    traceback.print_exc()
                    response = "❌ Xəta"
            elif re.match(r'^\+?\d{10,15}$', incoming_msg.replace(' ', '')):
                session['telefon'] = temizle_telefon(incoming_msg)
                response = f"✅ Yeniləndi!\n\n📱 {session['telefon']}\n\n*tesdiq* yazın"
            else:
                response = "❌ *tesdiq* və ya yeni nömrə"
        
        # ============================================
        # AD-SOYAD
        # ============================================
        elif session.get('adim') == 'ad_gozleyir':
            sozler = incoming_msg.split()
            if len(sozler) >= 2:
                session['musteri_adi'] = incoming_msg.title()
                session['telefon'] = temizle_telefon(from_number)
                session['adim'] = 'telefon_gozleyir'
                response = f"✅ {incoming_msg.title()}!\n\n📱 {session['telefon']}\n\n✅ Düzdür: *tesdiq*\n✏️ Dəyişdir: yeni nömrə"
            else:
                response = "❌ Ad və soyad\n\nMəsələn: Aysel Məmmədova"
        
        # ============================================
        # SAAT SEÇİMİ
        # ============================================
        elif session.get('adim') == 'saat_secimi':
            if incoming_msg == '0':
                response = "📅 Yeni tarix:\n\nFormat: 2025-11-05"
                session['adim'] = 'tarix_secimi'
            elif incoming_msg.isdigit():
                idx = int(incoming_msg) - 1
                bos = session.get('bos_saatlar', [])
                if 0 <= idx < len(bos):
                    secilen_saat = bos[idx]
                    session['secilen_saat'] = secilen_saat
                    session['adim'] = 'ad_gozleyir'
                    
                    response = f"✅ SAAT: {secilen_saat}\n\n"
                    response += f"━━━━━━━━━━━━━━━━━━\n"
                    response += f"💇 {session['secilen_usta'].get('xidmet')}\n"
                    response += f"👤 {session['secilen_usta'].get('ad')}\n"
                    response += f"📅 {session['secilen_tarix']}\n"
                    response += f"⏰ {secilen_saat}\n"
                    response += f"━━━━━━━━━━━━━━━━━━\n\n"
                    response += f"👤 Ad və soyadınızı yazın:"
                else:
                    response = f"❌ 1-{len(bos)} arası\n\n*0* - başqa tarix"
            else:
                response = "❌ Nömrə və ya *0*"
        
        # ============================================
        # TARİX SEÇİMİ
        # ============================================
        elif session.get('adim') == 'tarix_secimi':
            if re.match(r'^\d{4}-\d{2}-\d{2}$', incoming_msg):
                try:
                    tarix_obj = datetime.strptime(incoming_msg, '%Y-%m-%d')
                    bugun = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                    
                    if tarix_obj < bugun:
                        response = "❌ Keçmiş tarix!\n\nYeni tarix:"
                    else:
                        # Ustanın iş saatlarını göstər (HƏMIŞƏ HAMISI BOŞ)
                        usta = session['secilen_usta']
                        ish_saati = usta.get('ish_saatlari', '09:00-18:00')
                        bos_saatlar = saatlar_goster(ish_saati)
                        
                        session['secilen_tarix'] = incoming_msg
                        session['bos_saatlar'] = bos_saatlar
                        
                        gun_adlari = ['B.e', 'Ç.a', 'Ç', 'C.a', 'C', 'Ş', 'B']
                        gun = gun_adlari[tarix_obj.weekday()]
                        
                        response = f"📅 {incoming_msg} ({gun})\n\n"
                        response += f"⏰ SAATLAR:\n\n"
                        
                        for i, saat in enumerate(bos_saatlar, 1):
                            response += f"{i}️⃣ {saat}\n"
                        
                        response += f"\n0️⃣ Başqa tarix\n\nSaat nömrəsi:"
                        session['adim'] = 'saat_secimi'
                        
                        print(f"✅ Tarix: {incoming_msg}, Saatlar: {len(bos_saatlar)}", flush=True)
                
                except Exception as e:
                    print(f"❌ Tarix xətası: {e}", flush=True)
                    response = "❌ Format: 2025-11-05"
            else:
                response = "❌ Format: 2025-11-05"
        
        # ============================================
        # XİDMƏT SEÇİMİ
        # ============================================
        elif session.get('adim') == 'xidmet_secimi':
            if incoming_msg == '0':
                response = ana_menyu()
                session.clear()
            elif incoming_msg.isdigit() and 1 <= int(incoming_msg) <= len(session.get('ustalar', [])):
                idx = int(incoming_msg) - 1
                secilen = session['ustalar'][idx]
                session['secilen_usta'] = secilen
                
                response = f"✅ SEÇİLDİ!\n\n"
                response += f"💇 {secilen.get('xidmet')}\n"
                response += f"👤 {secilen.get('ad')}\n"
                response += f"💰 {secilen.get('qiymet')} AZN\n\n"
                response += f"📅 Tarix yazın:\n\nFormat: 2025-11-05"
                
                session['adim'] = 'tarix_secimi'
            else:
                response = "❌ Düzgün nömrə və ya *0*"
        
        # ============================================
        # ANA MENYU
        # ============================================
        elif 'salam' in incoming_msg.lower() or incoming_msg == '0':
            response = ana_menyu()
            session.clear()
        
        elif incoming_msg == '1':
            try:
                sheet = gs_client.open("Beauty_Salon_Bot").sheet1
                ustalar = [{k.strip(): v for k, v in u.items()} for u in sheet.get_all_records()]
                
                if not ustalar:
                    response = "❌ Xidmət yoxdur"
                else:
                    response = "💇 XİDMƏTLƏR:\n\n"
                    for i, u in enumerate(ustalar, 1):
                        response += f"{i}️⃣ {u.get('xidmet')} - {u.get('qiymet')} AZN\n   👤 {u.get('ad')}\n\n"
                    response += "0️⃣ Geri\n\nXidmət nömrəsi:"
                    
                    session['ustalar'] = ustalar
                    session['adim'] = 'xidmet_secimi'
            except Exception as e:
                print(f"❌ Xidmət xətası: {e}", flush=True)
                response = "❌ Xəta"
        
        elif incoming_msg == '2':
            try:
                qeyd_sheet = gs_client.open("Beauty_Salon_Bot").worksheet("Qeydiyyatlar")
                qeydler = qeyd_sheet.get_all_records()
                tel = temizle_telefon(from_number)
                
                menim = [q for q in qeydler 
                         if q.get('telefon') == tel 
                         and q.get('status') == 'tesdiqlenib']
                
                if menim:
                    response = "📋 QEYDİYYATLAR:\n\n"
                    for i, q in enumerate(menim, 1):
                        response += f"{i}. 💇 {q.get('xidmet')}\n"
                        response += f"   👤 {q.get('usta_adi')}\n"
                        response += f"   📅 {q.get('tarix')} ⏰ {q.get('saat')}\n\n"
                else:
                    response = "❌ Qeydiyyat yoxdur\n\n1️⃣ Yeni qeydiyyat"
            except:
                response = "❌ Xəta"
        
        elif incoming_msg == '3':
            response = f"📍 ÜNVAN\n\n🏢 Eslina Beauty\n\n{SALON_UNVAN}\n\n🗺️ https://maps.google.com/?q=40.4093,49.8671"
        
        elif incoming_msg == '4':
            response = f"☎️ ƏLAQƏ\n\n📱 {SALON_TELEFON}\n\n⏰ B.e-Cümə: 09:00-20:00\n⏰ Şənbə: 10:00-18:00"
        
        else:
            response = "❓ Başa düşmədim\n\n*salam* yazın 🌸"
        
        # GÖNDƏR
        twilio_client.messages.create(
            body=response,
            from_=TWILIO_WHATSAPP_NUMBER,
            to=from_number
        )
        
        print(f"✅ Göndərildi", flush=True)
        return 'OK', 200
    
    except Exception as e:
        print(f"❌ XƏTA: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return 'ERROR', 500

if __name__ == '__main__':
    print("="*60)
    print("✅ ESLINA BEAUTY BOT HAZIR!")
    print("="*60, flush=True)
    app.run(debug=True, port=5000, use_reloader=False)