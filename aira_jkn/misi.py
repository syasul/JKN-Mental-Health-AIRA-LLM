# misi.py -- definisi misi jangka panjang AIRA sebagai Agentic AI
# Mendukung keselamatan dan kesejahteraan mental pengguna
# Misi selesai jika pengguna merespon dengan baik terhadap rekomendasi
# yaitu menerima rekomendasi yang diberikan dan melaporkan perbaikan kondisi

class MisiAIRA:
    """
    Mendefinisikan misi jangka panjang AIRA:
    - menjaga keselamatan pengguna
    - mendukung kesejahteraan mental
    - memberikan follow-up berkala
    - menyarankan langkah kecil yang aman
    """
    MISI_UTAMA = (
        "AIRA membantu pengguna mengenali kondisi emosional, "
        "memberikan dukungan ringan, dan mengarahkan ke layanan kesehatan "
        "jika diperlukan tanpa memberikan diagnosis."
    )

    def get_misi(self):
        return self.MISI_UTAMA

    def tujuan_follow_up(self):
        return (
            "AIRA memastikan pengguna tetap aman, memantau perubahan gejala, "
            "dan membantu apakah rekomendasi sebelumnya sudah dilakukan."
        )
