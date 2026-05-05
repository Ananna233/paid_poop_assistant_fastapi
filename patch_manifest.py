tmpl = '/home/dongyy/poop_app/.buildozer/android/platform/python-for-android/pythonforandroid/bootstraps/sdl2/build/templates/AndroidManifest.tmpl.xml'
with open(tmpl, 'r') as f:
    lines = f.readlines()

# Remove duplicate usesCleartextTraffic lines (keep only first occurrence)
seen_cleartext = False
cleaned = []
for line in lines:
    if 'usesCleartextTraffic' in line:
        if not seen_cleartext:
            cleaned.append(line)
            seen_cleartext = True
        # else skip duplicate
    else:
        cleaned.append(line)

with open(tmpl, 'w') as f:
    f.writelines(cleaned)

result = ''.join(cleaned)
count = result.count('usesCleartextTraffic')
print(f'usesCleartextTraffic occurrences: {count} (should be 1)')
