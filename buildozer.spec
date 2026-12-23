[app]

# ऐप का नाम और पैकेज डिटेल्स
title = Ledger Dashboard
package.name = ledgerdashboard
package.domain = org.example

# फ़ोल्डर की कौन-सी फ़ाइलें APK में पैक होंगी
source.dir = .
source.include_exts = py,html,js,json,css,csv,db

# ऐप का वर्जन
version = 1.0

# ज़रूरी Python लाइब्रेरी (इसमें से 'android' हटा दिया है ताकि बिल्ड फेल न हो)
requirements = python3,kivy,numpy,pyjnius,sqlite3

# स्क्रीन ओरिएंटेशन और फुलस्क्रीन सेटिंग
orientation = portrait
fullscreen = 0

# Android परमिशन
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE

# Android SDK और Build-Tools वर्जन (यह sdkmanager वाले क्रैश को रोकेगा)
android.api = 33
android.minapi = 24
android.ndk = 25b
android.build_tools = 34.0.0
android.accept_sdk_license = True

# आर्किटेक्चर (ज़्यादातर आधुनिक Android फ़ोनों के लिए)
android.archs = arm64-v8a

# डेटा स्टोरेज को निजी रखने के लिए
android.private_storage = True

[buildozer]

# लॉग का स्तर (2 = पूरी डिटेल दिखेगी ताकि एरर पकड़ा जा सके)
log_level = 2

# रूट यूज़र चेतावनी
warn_on_root = 1
