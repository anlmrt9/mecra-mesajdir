#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mecra Mesajdır (MERT) — Örnek Veri Ekleme Scripti
=================================================
Bu script mevcut veritabanına ek örnek kampanyalar (Kriz İletişimi, Ürün Lansmanı vb.)
ve mesaj zincirleri ekler.
"""

import sys
import io
import pyodbc

# Windows konsolunda UTF-8 çıktısı için
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if sys.stderr.encoding != 'utf-8':
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

DRIVER = "{ODBC Driver 17 for SQL Server}"
SERVER = "MERTPC\\SQLEXPRESS"
DB_NAME = "Mecra_Mesajdır_DB"

conn_str = (
    f"DRIVER={DRIVER};"
    f"SERVER={SERVER};"
    f"DATABASE={DB_NAME};"
    "Trusted_Connection=yes;"
)

def ensure_platform(cursor, platform_name):
    """Platform varsa ID'sini döner, yoksa oluşturup ID'sini döner."""
    cursor.execute("SELECT PlatformID FROM dbo.Platforms WHERE PlatformName = ?", (platform_name,))
    row = cursor.fetchone()
    if row:
        return row[0]
    
    # Yoksa oluştur
    cursor.execute("INSERT INTO dbo.Platforms (PlatformName) OUTPUT INSERTED.PlatformID VALUES (?)", (platform_name,))
    return cursor.fetchone()[0]

def insert_campaign_data(cursor, title, description, messages_data):
    """
    messages_data format: 
    [
        {"platform": "Core", "text": "...", "seq_sim": 1.0, "cum_sim": 1.0, "is_breaking": 0},
        ...
    ]
    """
    # Kampanya Ekle
    cursor.execute("INSERT INTO dbo.Campaigns (Title, Description) OUTPUT INSERTED.CampaignID VALUES (?, ?)", (title, description))
    campaign_id = cursor.fetchone()[0]

    parent_msg_id = None
    step_order = 0

    for msg in messages_data:
        plat_id = ensure_platform(cursor, msg['platform'])
        
        # Mesaj Ekle
        if parent_msg_id is None:
            cursor.execute(
                "INSERT INTO dbo.Messages (CampaignID, PlatformID, ParentMessageID, StepOrder, MessageText) OUTPUT INSERTED.MessageID VALUES (?, ?, NULL, ?, ?)",
                (campaign_id, plat_id, step_order, msg['text'])
            )
        else:
            cursor.execute(
                "INSERT INTO dbo.Messages (CampaignID, PlatformID, ParentMessageID, StepOrder, MessageText) OUTPUT INSERTED.MessageID VALUES (?, ?, ?, ?, ?)",
                (campaign_id, plat_id, parent_msg_id, step_order, msg['text'])
            )
        msg_id = cursor.fetchone()[0]

        # Skor Ekle
        cursor.execute(
            "INSERT INTO dbo.DegradationScores (MessageID, SequentialSimilarity, CumulativeSimilarity, IsBreakingPoint) VALUES (?, ?, ?, ?)",
            (msg_id, msg['seq_sim'], msg['cum_sim'], msg['is_breaking'])
        )

        parent_msg_id = msg_id
        step_order += 1
        
    return campaign_id

def main():
    print(f"Bağlantı kuruluyor: {SERVER} -> {DB_NAME}...")
    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
    except Exception as e:
        print(f"Bağlantı hatası: {e}")
        return

    # KAMPANYA 2: Kriz İletişimi
    campaign2 = {
        "title": "Kriz İletişimi — Ürün Geri Çağırma",
        "desc": "Resmi bir geri çağırma duyurusunun Core'dan çıkıp X'te nasıl bir panik mesajına dönüştüğünü inceler.",
        "messages": [
            {
                "platform": "Core",
                "text": "Değerli müşterilerimiz, Alpha model ürünümüzde tespit edilen nadir bir donanım sorunu sebebiyle, güvenlik önlemi olarak ilgili seriyi geri çağırıyoruz. İade ve değişim süreciyle ilgili detaylar resmi web sitemizdedir.",
                "seq_sim": 1.0000, "cum_sim": 1.0000, "is_breaking": 0
            },
            {
                "platform": "LinkedIn",
                "text": "Müşteri güvenliği önceliğimizdir. Alpha model ürünümüzle ilgili başlattığımız proaktif geri çağırma programının detaylarına web sitemizden ulaşabilirsiniz. Yaşanan aksaklık için özür dileriz.",
                "seq_sim": 0.8500, "cum_sim": 0.8500, "is_breaking": 0
            },
            {
                "platform": "X",
                "text": "Alpha model cihazları donanım sorunu yüzünden geri çağırıyoruz. Detaylar sitede. Özür dileriz.",
                "seq_sim": 0.7000, "cum_sim": 0.6000, "is_breaking": 0
            },
            {
                "platform": "X",
                "text": "Alpha modeli bozukmuş, cihazları topluyorlar! Güvenlik sorunu varmış, elinizde patlayabilir 😱 #skandal",
                "seq_sim": 0.5000, "cum_sim": 0.3000, "is_breaking": 1
            }
        ]
    }

    # KAMPANYA 3: Yeni Özellik Lansmanı
    campaign3 = {
        "title": "Ürün Lansmanı — AI Veri Analizi",
        "desc": "Kurumsal bir yeni özellik duyurusunun farklı kitlelere göre nasıl şekillendiğini ölçer.",
        "messages": [
            {
                "platform": "Core",
                "text": "Yapay zeka destekli yeni veri analiz platformumuz DataMind'ı duyurmaktan gurur duyuyoruz. Artık karmaşık veri setlerini saniyeler içinde anlamlandırabilir, öngörülü otomatik raporlar üretebilirsiniz.",
                "seq_sim": 1.0000, "cum_sim": 1.0000, "is_breaking": 0
            },
            {
                "platform": "Bülten",
                "text": "Yeni ürünümüz DataMind ile tanışın! Yapay zeka destekli altyapısıyla veri analizini hızlandırıyor ve otomatik raporlama sunuyoruz. Hemen ücretsiz deneme sürümünü başlatın.",
                "seq_sim": 0.9000, "cum_sim": 0.9000, "is_breaking": 0
            },
            {
                "platform": "X",
                "text": "Yapay zeka ile saniyeler içinde veri analizi yapan yeni aracımız DataMind çıktı! 🚀 Denemek için link profilde.",
                "seq_sim": 0.8000, "cum_sim": 0.7200, "is_breaking": 0
            },
            {
                "platform": "LinkedIn",
                "text": "Ekip olarak aylardır üzerinde çalıştığımız yapay zeka analiz aracı DataMind yayında. Veri bilimciler için saniyeler içinde analiz ve raporlama imkanı sunuyor. Bu süreçte emeği geçen tüm ekibi tebrik ederim. 👏",
                "seq_sim": 0.7500, "cum_sim": 0.5400, "is_breaking": 0
            }
        ]
    }

    print("Örnek veriler ekleniyor...")
    try:
        c2_id = insert_campaign_data(cursor, campaign2['title'], campaign2['desc'], campaign2['messages'])
        print(f"  ✓ {campaign2['title']} eklendi (CampaignID: {c2_id}).")
        
        c3_id = insert_campaign_data(cursor, campaign3['title'], campaign3['desc'], campaign3['messages'])
        print(f"  ✓ {campaign3['title']} eklendi (CampaignID: {c3_id}).")
        
        conn.commit()
        print("Tüm işlemler başarıyla kaydedildi!")
    except Exception as e:
        conn.rollback()
        print(f"Hata oluştu, değişiklikler geri alındı: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    main()
