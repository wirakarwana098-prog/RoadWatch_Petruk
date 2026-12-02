#modul algoritma struktur data (implementasi Selection Sort, Bubble Sort, Insertion Sort, Linear Search, Binary Search, dan Rekursi)
#library datetime (mengimpor datetime untuk mengurai string tanggal saat pengurutan kronologis)
from datetime import datetime


#comparator sorting - kunci prioritas (mengembalikan tuple pembanding berdasarkan skor tertinggi, jumlah pelapor, lalu kode)
def kunci_prioritas(item):
    return (item["skor"], item["jumlah_pelapor"], item["kode"])


#comparator sorting - kunci pelapor (mengembalikan tuple pembanding berdasarkan jumlah pelapor terbanyak, skor, lalu kode)
def kunci_pelapor(item):
    return (item["jumlah_pelapor"], item["skor"], item["kode"])


#comparator sorting - kunci tanggal & error handling (mengurai string tanggal ke objek datetime untuk pengurutan terbaru)
def kunci_tanggal(item):
    try:
        tgl = datetime.strptime(item["tanggal"], "%d-%m-%Y")
    except ValueError:
        tgl = datetime.min
    return (tgl, item["skor"], item["kode"])


#sorting - selection sort (memilih laporan dengan skor prioritas tertinggi pada tiap iterasi dan menukarnya ke posisi depan)
def selection_sort_prioritas(data):
    arr = list(data)
    n = len(arr)
    for i in range(n):
        idx_max = i
        for j in range(i + 1, n):
            if kunci_prioritas(arr[j]) > kunci_prioritas(arr[idx_max]):
                idx_max = j
        arr[i], arr[idx_max] = arr[idx_max], arr[i]
    return arr


#sorting - bubble sort (mengurutkan laporan berdasarkan pelapor terbanyak dengan optimasi flag swapped untuk berhenti lebih awal)
def bubble_sort_prioritas(data):
    arr = list(data)
    n = len(arr)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            if kunci_pelapor(arr[j]) < kunci_pelapor(arr[j + 1]):
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
        if not swapped:
            break
    return arr


#sorting - insertion sort tanggal (menyisipkan setiap laporan ke posisi terurut menurun berdasarkan tanggal pelaporan terbaru)
def insertion_sort_prioritas(data):
    arr = list(data)
    for i in range(1, len(arr)):
        key_item = arr[i]
        j = i - 1
        while j >= 0 and kunci_tanggal(arr[j]) < kunci_tanggal(key_item):
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key_item
    return arr


#sorting - insertion sort kode (mengurutkan laporan menaik berdasarkan kode RW-XXXX sebagai prasyarat algoritma binary search)
def insertion_sort_kode(data):
    arr = list(data)
    for i in range(1, len(arr)):
        key_item = arr[i]
        j = i - 1
        while j >= 0 and arr[j]["kode"].upper() > key_item["kode"].upper():
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key_item
    return arr


#searching - linear search (menelusuri seluruh daftar laporan secara berurutan untuk mencocokkan target kode laporan)
def linear_search_kode(data, target_kode):
    target = str(target_kode or "").strip().upper()
    for item in data:
        if item["kode"].upper() == target:
            return item
    return None


#searching - binary search (mencari target kode pada daftar terurut dengan membagi dua ruang pencarian di setiap langkah)
def binary_search_kode(data_terurut, target_kode):
    target = str(target_kode or "").strip().upper()
    low = 0
    high = len(data_terurut) - 1
    while low <= high:
        mid = (low + high) // 2
        kode_mid = data_terurut[mid]["kode"].upper()
        if kode_mid == target:
            return data_terurut[mid]
        if kode_mid < target:
            low = mid + 1
        else:
            high = mid - 1
    return None


#rekursi - akumulasi pelapor (menghitung total jumlah pelapor dari seluruh daftar laporan secara rekursif)
def total_pelapor_rekursif(daftar, indeks=0):
    if indeks >= len(daftar):
        return 0
    return int(daftar[indeks]["jumlah_pelapor"]) + total_pelapor_rekursif(daftar, indeks + 1)