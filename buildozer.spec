[app]
title = Ledger Dashboard
package.name = ledgerdashboard
package.domain = org.example
source.dir = .
source.include_exts = py,html,js,json,css,csv,db
version = 1.0
requirements = python3,kivy,numpy,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.api = 31
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
android.build_tools_version = 33.0.2

[buildozer]
log_level = 2
warn_on_root = 1
