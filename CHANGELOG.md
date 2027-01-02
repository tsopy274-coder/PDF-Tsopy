# Changelog — PDF-Tsopy

Όλες οι σημαντικές αλλαγές του PDF-Tsopy καταγράφονται εδώ.
All notable changes to PDF-Tsopy are documented here.

---

## [1.7.4] — 2027-01-01

### Ελληνικά

**Προστέθηκε**

* Ιταλικά και ισπανικά σε όλο το πρόγραμμα: μενού, καρτέλες, παράθυρα, σφραγίδες, οθόνη εκκίνησης και ανάγνωση με φωνή (Elsa, Diego, Elvira, Álvaro). Αλλαγή από το κουμπί 🌐 πάνω δεξιά.
* Πρώτη εκκίνηση σε καινούριο υπολογιστή: το πρόγραμμα ανοίγει στη γλώσσα των Windows. Σε υπολογιστή με ώρα Ελλάδας ή Κύπρου ανοίγει στα ελληνικά. Όποιος έχει ήδη το πρόγραμμα δεν βλέπει αλλαγή.
* Βοήθεια › «Συνδέσεις Internet»: με ένα κλικ κλείνουν όλες οι συνδέσεις του προγράμματος (ενημερώσεις, έλεγχος CVE, online φωνές, AI cloud, ενεργοποίηση). Η τοπική AI στον ίδιο υπολογιστή συνεχίζει να δουλεύει.

**Διορθώθηκε**

* Αγγλικά, γαλλικά, γερμανικά: το παράθυρο κωδικού για κλειδωμένα PDF, μέρος της σάρωσης, μηνύματα της υπογραφής και μηνύματα σφάλματος έβγαιναν στα ελληνικά. Τώρα βγαίνουν στη γλώσσα του προγράμματος.
* Ρυθμίσεις AI: τα κουμπιά δεν κόβονται πλέον.
* Η εγκατάσταση γίνεται χωρίς κωδικό.

### English

**Added**

* Italian and Spanish throughout the program: menus, tabs, windows, stamps, start screen and read aloud (Elsa, Diego, Elvira, Álvaro). Change it with the 🌐 button at the top right.
* First start on a new computer: the program opens in the language of Windows. On computers set to the time of Greece or Cyprus it opens in Greek. Nothing changes for existing users.
* Help › “Internet connections”: one click closes every connection of the program (updates, CVE check, online voices, cloud AI, activation). Local AI on the same computer keeps working.

**Fixed**

* English, French, German: the password window for locked PDFs, part of the scan window, signature messages and error messages were shown in Greek. They now follow the language of the program.
* AI settings: the buttons are no longer cut off.
* The installer no longer asks for a password.

---

## [1.7.0] — 2026-12-20

### Ελληνικά

**Έκδοση 1.7.0**

Άδεια χρήσης και δοκιμή:
* Οι πρώτες **20 εκκινήσεις** είναι δωρεάν, με όλες τις λειτουργίες.
* Άδεια **15 € (PayPal)** — εφάπαξ, χωρίς συνδρομή. Ισχύει για την τρέχουσα και τις επόμενες εκδόσεις.
* Κωδικός ενεργοποίησης μορφής `TSOPY-3-XXXX-XXXX-XXXX`. Η ενεργοποίηση γίνεται online και ο κάθε κωδικός ισχύει για 1 υπολογιστή.
* Οι παλιοί κωδικοί `TSOPY-2` συνεχίζουν να δουλεύουν.
* Χωρίς άδεια το πρόγραμμα συνεχίζει να δουλεύει — μόνο οι καρτέλες **Επεξεργασία** και **Μετατροπή** κλειδώνουν μετά τις 20 εκκινήσεις.
* Ο κωδικός εγκατάστασης στέλνεται δωρεάν με email από την ιστοσελίδα.

Νέα και διορθώσεις:
* **OCR:** Διορθώθηκε σοβαρό σφάλμα στα ελληνικά. Στα σκαναρισμένα PDF που γίνονταν «αναζητήσιμα», τα ελληνικά γράμματα αντικαθίσταντο στο κρυφό κείμενο με «·». Πλέον η αναζήτηση, η αντιγραφή και η ανάγνωση φωνής δουλεύουν κανονικά. Τα PDF που είχαν γίνει αναζητήσιμα με παλαιότερη έκδοση πρέπει να περάσουν OCR ξανά από το αρχικό σκαναρισμένο αρχείο.
* **Ανάγνωση φωνής:** σταθερότερη επιλογή φωνής ανά σελίδα, λιγότερες διακοπές, και σωστή εκφώνηση αριθμών, λιστών, ευρώ (€) και ποσοστών (%) στα ελληνικά.
* **Εγχειρίδιο χρήσης** σε 4 γλώσσες (PDF) στην ιστοσελίδα pdf-tsopy.gr.

Λήψη και έλεγχος:
* Επίσημη λήψη: https://pdf-tsopy.gr
* Το SHA-256 του installer αναγράφεται στη σελίδα λήψης και στο GitHub Releases.
* Απαιτεί Windows 10 / 11 (64-bit).

Λειτουργίες:
* Επεξεργασία κειμένου και εικόνων, υδατογράφημα, υπογραφή
* OCR — αναγνώριση κειμένου από σαρωμένα έγγραφα, επιλογή DPI (300 / 400 / 500 / 600)
* Μετατροπή PDF σε Word, Excel, εικόνες, κείμενο και Markdown
* Συγχώνευση, διαχωρισμός, εισαγωγή, περικοπή, αλλαγή μεγέθους σελίδων
* Σχολιασμός, επισήμανση, υπογράμμιση
* Κρυπτογράφηση / προστασία με κωδικό, συμπίεση PDF
* Σάρωση μέσω WIA και Canon IJ Scan Utility
* Εκτύπωση με διπλή όψη και χρώμα, πολλαπλά έγγραφα / tabs
* 4 γλώσσες: Ελληνικά, Αγγλικά, Γαλλικά, Γερμανικά
* Τοπική επεξεργασία — χωρίς υποχρεωτικό cloud

### English

**Version 1.7.0 — Current release**

License and trial:
* The first **20 launches** are free, with all features.
* **15 € licence (PayPal)** — one-time, no subscription. Valid for the current and later versions.
* Activation code format `TSOPY-3-XXXX-XXXX-XXXX`. Activation is online and each code is valid for 1 PC.
* Old `TSOPY-2` codes keep working.
* Without a licence the app keeps working — only the **Edit** and **Convert** tabs lock after 20 launches.
* The installer password is sent free by email from the website.

New and fixed:
* **OCR:** fixed a serious bug with Greek. In scanned PDFs made searchable, Greek letters were replaced by "·" in the hidden text layer. Search, copy and read-aloud now work correctly. PDFs made searchable with an earlier version must be OCR'd again from the original scan.
* **Read aloud:** more stable voice selection per page, fewer interruptions, and correct reading of numbers, lists, euro (€) and percentages (%) in Greek.
* **User manual** in 4 languages (PDF) on the website pdf-tsopy.gr.

Download and verification:
* Official download: https://pdf-tsopy.gr
* The installer SHA-256 is shown on the download page and on GitHub Releases.
* Requires Windows 10 / 11 (64-bit).

---

## [1.6.5] — 2026-12-10

* Trial: 20 launches. Licence for 1.6.5 only, codes `TSOPY-2-XXXX-XXXX-XXXX`.
* Δοκιμή 20 εκκινήσεων. Άδεια μόνο για την 1.6.5, κωδικοί `TSOPY-2-XXXX-XXXX-XXXX`.

## [1.6.0] — Προηγούμενη έκδοση / Previous release

* Δοκιμή 6 εκκινήσεων. / Trial: 6 launches.

---

## Links / Σύνδεσμοι

* Website / Ιστοσελίδα: https://pdf-tsopy.gr
* Download / Λήψη: https://github.com/tsopy274-coder/PDF-Tsopy/releases/latest
* Email: tsopy274@gmail.com
* Developer: Haris Tsopelas — https://github.com/tsopy274-coder
 
