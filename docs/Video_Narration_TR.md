# Video narration (Turkish, student's own voice) – max. 3 minutes

The recording of the running application is made by `e2e/demo_video.py` (scenes 1–5); the narration below is read by the student. Scenes 0 and 6 are title cards.

| Scene | Test cases | Narration (Turkish) |
|---|---|---|
| 0 | – | Merhaba, ben Efe Koca, öğrenci numaram 220706037. SE 342 final projem olan Teknik Servis ve Onarım Takip Sistemi'ni gösteriyorum. |
| 1 | TC-13 | Uygulama Flask ile yazıldı ve vizedeki MySQL veritabanını kullanıyor. Bu ana sayfa. Yeni modülüm kural tabanlı uyarılar: üç günden uzun karar bekleyen teklifler ve beş günden uzun süren onarımlar için uyarı gösteriliyor. TC-13'te dört uyarı bekliyordum ve gerçekten dört uyarı görünüyor. Beş gün süren dokuz numaralı onarım da sınır değerde olduğu için listede. |
| 2 | TC-05, TC-14 | Şimdi beş numaralı kayıttayım ve teknisyen olarak çalışıyorum. Teklif henüz kabul edilmedi. TC-05'te onarımın reddedilmesini bekliyordum. Onarımı başlatmayı deniyorum ve sistem 'onarım ancak teklif kabul edildikten sonra başlar' diyerek reddediyor. Şimdi teklifi kabul ediyorum. TC-14'te bu teklifin uyarısının hemen kaybolmasını bekliyordum: uyarı sayısı dörtten üçe düştü. Onarımı tekrar başlatıyorum ve durum IN_REPAIR oldu. Beklenen ve gerçekleşen sonuç aynı, iki test de geçti. |
| 3 | TC-15, TC-17 | Koordinatör olarak uyarı kuralları sayfasındayım. Eşik değeri 1 ile 30 gün arasında bir tam sayı olmalı. TC-15'te sınır değerleri deniyorum. Sıfır yazıyorum ve reddediliyor. Otuz bir yazıyorum, o da reddediliyor ve kayıtlı değer üç olarak kalıyor. Şimdi iki kurala da 30 yazıyorum, bu değer kabul ediliyor. TC-17'de hiçbir koşul sağlanmadığında uyarı panelinin hiç görünmemesini bekliyordum. Panel kayboldu ve aktif uyarı sayısı sıfır. |
| 4 | TC-03 | Bu bölüm vizedeki fonksiyonlardan. Bir numaralı yeni kaydı bir koordinatöre atamaya çalışıyorum. TC-03'te bunun reddedilmesini bekliyordum ve sistem 'seçilen çalışan teknisyen değil' diyor. Teknisyen Zeynep Arslan'ı seçince atama kabul ediliyor ve durum ASSIGNED oluyor. |
| 5 | TC-08 | Son olarak teknisyen Mehmet Kaya'nın açık kayıtları burada. Beklenen beş kayıt açılış tarihine göre sıralı ve kapalı olan on iki numaralı kayıt listede yok. |
| 6 | – | Toplam 17 test tasarladım ve gerçek MySQL üzerinde çalıştırdım. Testler iki hata buldu; ikisini de Jira'ya kaydettim, düzelttim ve yeniden test ettim. Dinlediğiniz için teşekkürler. |
