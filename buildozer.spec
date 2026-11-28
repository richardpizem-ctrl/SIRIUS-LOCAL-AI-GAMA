[app]
title = SIRIUS GAMA
package.name = siriusgama
package.domain = org.siriuslocalai
source.dir = .
source.include_exts = py,json,kv,png,jpg,atlas
source.exclude_dirs = tests,private-data
version = 0.1.3
requirements = python3,kivy
orientation = portrait
android.archs = arm64-v8a
android.api = 36
android.ndk = 29
p4a.branch = develop

[buildozer]
log_level = 2
