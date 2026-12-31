#!/usr/bin/env python3
"""TexShrink — Texture Optimizer untuk Godot.

GUI desktop (PySide6) untuk kompresi/konversi texture batch, PDF tools,
dan export KTX2/Basis Universal, dengan mark format yang cocok untuk Godot.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QUrl, QSize, QTimer, QByteArray, QEvent
from PySide6.QtGui import QDesktopServices, QIcon, QColor, QBrush, QPixmap, QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QFormLayout, QGroupBox, QLabel, QPushButton, QComboBox,
    QSlider, QSpinBox, QCheckBox, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QListWidget, QListWidgetItem, QProgressBar,
    QFileDialog, QMessageBox, QSplitter, QScrollArea, QSizePolicy, QTextBrowser,
    QToolButton, QFrame, QDialog, QMenu, QInputDialog,
)

import compare
import engine
import formats
import i18n
import settings
import workers

tr = i18n.tr

if getattr(sys, "frozen", False):
    APP_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
else:
    APP_DIR = Path(__file__).resolve().parent
APP_NAME = "TexShrink"


def _ensure_tool_path() -> None:
    """Pastikan ~/.local/bin dll. masuk PATH (penting saat dijalankan dari AppImage/shortcut)."""
    extra = [str(Path.home() / ".local" / "bin"), "/usr/local/bin"]
    cur = os.environ.get("PATH", "")
    parts = cur.split(os.pathsep) if cur else []
    add = [p for p in extra if p not in parts and Path(p).is_dir()]
    if add:
        os.environ["PATH"] = os.pathsep.join(add + parts)


_ensure_tool_path()
TOOLS = engine.tools_status()
TOKTX_OK = bool(TOOLS.get("toktx") or TOOLS.get("ktx"))

COLOR_GREEN = "#4caf50"
COLOR_AMBER = "#e0a020"
COLOR_RED = "#e05a5a"

PRESETS = [
    ("balanced", "Seimbang (rekomendasi · q85)"),
    ("lossless", "Lossless — kualitas 100% (aman)"),
    ("max", "Kecil maksimal (q65)"),
    ("custom", "Custom"),
]

MAXDIMS = [
    (0, "Tidak diubah"),
    (4096, "Maks 4096 px"),
    (2048, "Maks 2048 px"),
    (1024, "Maks 1024 px"),
    (512, "Maks 512 px"),
]

def _pretty_home(p: Path) -> str:
    try:
        return str(Path(p)).replace(str(Path.home()), "~", 1)
    except Exception:
        return str(p)


OUTPUT_MODES = [
    ("default", f"Folder default — {_pretty_home(settings.DEFAULT_OUTPUT_DIR)}"),
    ("optimized", "Folder optimized/ di sebelah file"),
    ("folder", "Folder pilihan…"),
    ("overwrite", "Timpa file asli (hati-hati)"),
]


def _fmt_preset_text(target_key: str) -> str:
    return (f"<b>{formats.t_badge(target_key)}</b> — {formats.t_desc(target_key)}"
            f"<br><span style='color:gray'>🎮 Godot: {formats.t_godot(target_key)}</span>")


def _fill_target_combo(combo: QComboBox) -> None:
    for t in formats.TARGETS:
        label = formats.t_label(t.key)
        if t.key in ("ktx2_etc1s", "ktx2_uastc") and not TOKTX_OK:
            label += tr("  — toktx belum terpasang")
        combo.addItem(label, t.key)
        idx = combo.count() - 1
        combo.setItemData(
            idx,
            f"{formats.t_badge(t.key)}\n{formats.t_desc(t.key)}\nGodot: {formats.t_godot(t.key)}",
            Qt.ItemDataRole.ToolTipRole)


def _translate_widget_tree(root) -> None:
    """Terjemahkan teks statis widget (dibangun dengan literal Indonesia) ke English."""
    if i18n.get_language() != "en":
        return
    from PySide6.QtWidgets import (QAbstractButton, QComboBox, QGroupBox, QLabel, QLineEdit,
                                   QSpinBox, QTabWidget, QTableWidget)
    widgets = [root] + root.findChildren(QWidget)
    for w in widgets:
        if isinstance(w, QLabel) and w.text():
            t = tr(w.text())
            if t != w.text():
                w.setText(t)
        elif isinstance(w, QAbstractButton) and w.text():
            t = tr(w.text())
            if t != w.text():
                w.setText(t)
        elif isinstance(w, QGroupBox) and w.title():
            t = tr(w.title())
            if t != w.title():
                w.setTitle(t)
        elif isinstance(w, QLineEdit) and w.placeholderText():
            t = tr(w.placeholderText())
            if t != w.placeholderText():
                w.setPlaceholderText(t)
        elif isinstance(w, QComboBox):
            for i in range(w.count()):
                txt = w.itemText(i)
                t = tr(txt)
                if t != txt:
                    w.setItemText(i, t)
        elif isinstance(w, QTabWidget):
            for i in range(w.count()):
                txt = w.tabText(i)
                t = tr(txt)
                if t != txt:
                    w.setTabText(i, t)
        elif isinstance(w, QTableWidget):
            for c in range(w.columnCount()):
                it = w.horizontalHeaderItem(c)
                if it is not None:
                    t = tr(it.text())
                    if t != it.text():
                        it.setText(t)
        elif isinstance(w, QSpinBox) and w.specialValueText():
            t = tr(w.specialValueText())
            if t != w.specialValueText():
                w.setSpecialValueText(t)
        if isinstance(w, (QWidget,)) and w.toolTip():
            t = tr(w.toolTip())
            if t != w.toolTip():
                w.setToolTip(t)


# ===========================================================================
# Tab Kompres
# ===========================================================================


@dataclass
class CompressRow:
    path: str
    info: Optional[engine.ImageInfo]
    size: int
    vram_item: QTableWidgetItem
    combo: QComboBox
    result_item: QTableWidgetItem
    status_item: QTableWidgetItem
    result: Optional[engine.JobResult] = None


class CompressTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows: list[CompressRow] = []
        self._row_by_path: dict[str, CompressRow] = {}
        self.worker: Optional[workers.CompressWorker] = None
        self.last_out_dir: Optional[str] = None
        self._done_count = 0
        self._folder_path = ""      # pilihan folder mode "folder" (dipersist)
        self._outmode_prev: Optional[str] = None
        self._build_ui()

    @staticmethod
    def _compact_combo(combo: QComboBox, chars: int = 16) -> None:
        combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(chars)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        banner = QLabel(
            "ℹ️ Format source (PNG/JPG/WebP) mempengaruhi ukuran repo & kecepatan impor. "
            "Hemat <b>VRAM</b> diatur di Godot: <b>Import → Compress Mode</b> "
            "(<b>Basis Universal</b> disarankan untuk albedo; VRAM Compressed default S3TC/ETC2, BC7 baru kalau High Quality) "
            "+ centang <b>Normal Map</b> bila perlu. ⚠️ Di Godot 4.7, <b>.ktx2 sRGB di-decompress loader KTX2</b> jadi RGBA8 — "
            "pakai KTX2 hanya untuk data linear / uji coba."
        )
        banner.setWordWrap(True)
        banner.setTextFormat(Qt.TextFormat.RichText)
        banner.setObjectName("banner")
        banner.setStyleSheet(
            "QLabel#banner { background: rgba(80,140,255,0.14);"
            " border: 1px solid rgba(80,140,255,0.35); border-radius: 6px; padding: 8px 10px; }"
        )
        root.addWidget(banner)

        split = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(split, 1)

        # ---------------- panel kiri (settings) ----------------
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 6, 0)
        left_lay.setSpacing(10)

        grp_fmt = QGroupBox(tr("Kualitas / Format"))
        form = QFormLayout(grp_fmt)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setSpacing(8)

        self.preset_combo = QComboBox()
        for key, label in PRESETS:
            self.preset_combo.addItem(tr(label), key)
        self.preset_combo.setToolTip(
            "Preset mengatur slider kualitas:\n"
            "• Seimbang — q85, PNG→palette pngquant\n"
            "• Lossless — kualitas 100% (oxipng / jpegoptim lossless / webp lossless)\n"
            "• Kecil maksimal — q65"
        )
        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        self._compact_combo(self.preset_combo, 18)
        form.addRow("Preset:", self.preset_combo)

        qrow = QHBoxLayout()
        self.quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.quality_slider.setRange(10, 100)
        self.quality_slider.setValue(85)
        self.quality_slider.setSingleStep(5)
        self.quality_slider.setPageStep(5)
        self.quality_slider.setTickInterval(10)
        self.quality_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.quality_slider.setToolTip(
            "Trade-off ukuran vs kualitas:\n"
            "• PNG palette: pngquant pakai rentang Q-20 .. Q\n"
            "• JPG / WebP: kualitas encode = Q\n"
            "• KTX2 ETC1S: Q → qlevel 1–255 (Q85 ≈ qlevel 128 rekomendasi Godot; Q100 = 255)\n"
            "• KTX2 UASTC: Q → quality 0–4 (Q85 = 2)"
        )
        self.quality_slider.valueChanged.connect(self._on_quality_changed)
        self.quality_value = QLabel("85%")
        self.quality_value.setMinimumWidth(42)
        self.quality_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        qrow.addWidget(self.quality_slider, 1)
        qrow.addWidget(self.quality_value)
        form.addRow("Kualitas:", qrow)

        self.target_combo = QComboBox()
        _fill_target_combo(self.target_combo)
        self.target_combo.currentIndexChanged.connect(self._on_global_target_changed)
        self._compact_combo(self.target_combo, 18)
        form.addRow("Target format:", self.target_combo)

        self.target_info = QLabel()
        self.target_info.setWordWrap(True)
        self.target_info.setTextFormat(Qt.TextFormat.RichText)
        self.target_info.setStyleSheet("padding: 6px 8px; border-radius: 6px; background: rgba(128,128,128,0.12);")
        form.addRow(self.target_info)

        self.role_combo = QComboBox()
        for key, label in formats.ROLES:
            self.role_combo.addItem(tr(label), key)
        self.role_combo.setToolTip(
            "Jenis texture. Auto mendeteksi normal map dari nama file "
            "(…_normal, …_n, …_nrm, …_bump). Normal map dipaksa lossless / KTX2 UASTC."
        )
        self.role_combo.currentIndexChanged.connect(lambda _i: self.refresh_hints())
        self._compact_combo(self.role_combo, 18)
        form.addRow("Texture role:", self.role_combo)

        self.maxdim_combo = QComboBox()
        for val, label in MAXDIMS:
            self.maxdim_combo.addItem(tr(label), val)
        self.maxdim_combo.currentIndexChanged.connect(lambda _i: self.refresh_hints())
        self._compact_combo(self.maxdim_combo, 18)
        form.addRow("Max dimensi:", self.maxdim_combo)

        self.strip_check = QCheckBox("Strip metadata (EXIF/dll)")
        self.strip_check.setChecked(True)
        self.strip_check.setToolTip("Buang metadata yang tidak perlu supaya file lebih kecil & privat.")
        form.addRow(self.strip_check)

        left_lay.addWidget(grp_fmt)

        grp_out = QGroupBox("Output")
        form2 = QFormLayout(grp_out)
        form2.setSpacing(8)
        self.outmode_combo = QComboBox()
        for key, label in OUTPUT_MODES:
            if key == "default":
                label = tr("Folder default — {path}",
                           path=_pretty_home(settings.DEFAULT_OUTPUT_DIR))
            else:
                label = tr(label)
            self.outmode_combo.addItem(label, key)
        self.outmode_combo.currentIndexChanged.connect(self._on_outmode_changed)
        self._compact_combo(self.outmode_combo, 18)
        form2.addRow("Lokasi:", self.outmode_combo)

        frow = QHBoxLayout()
        self.outdir_edit = QLineEdit()
        self.outdir_edit.setPlaceholderText("Pilih folder output…")
        self.outdir_edit.setToolTip(tr(
            "Lokasi penyimpanan hasil. Mode 'Folder default' memakai {path}.",
            path=_pretty_home(settings.DEFAULT_OUTPUT_DIR)))
        self.outdir_edit.setEnabled(False)
        self.outdir_browse = QToolButton()
        self.outdir_browse.setText("…")
        self.outdir_browse.setEnabled(False)
        self.outdir_browse.clicked.connect(self._browse_outdir)
        frow.addWidget(self.outdir_edit, 1)
        frow.addWidget(self.outdir_browse)
        form2.addRow("Folder:", frow)

        self.backup_check = QCheckBox("Backup .orig sebelum menimpa")
        self.backup_check.setChecked(True)
        self.backup_check.setEnabled(False)
        form2.addRow(self.backup_check)

        self.suffix_edit = QLineEdit()
        self.suffix_edit.setPlaceholderText("kosong (contoh: _opt)")
        form2.addRow("Suffix nama:", self.suffix_edit)

        self.pattern_edit = QLineEdit()
        self.pattern_edit.setText("{name}{ext}")
        self.pattern_edit.setPlaceholderText("{name}{ext}")
        self.pattern_edit.setToolTip(
            "Pola rename file hasil (langsung saat kompres):\n"
            "{name}   nama file asli (tanpa ekstensi)\n"
            "{ext}    ekstensi hasil, mis. .png / .webp / .ktx2\n"
            "{parent} nama folder sumber\n"
            "{role}   role texture (albedo/normal/data/ui)\n"
            "{w} {h}  lebar & tinggi\n"
            "{date}   tanggal hari ini (YYYYMMDD)\n\n"
            "Contoh: {name}_{w}x{h}{ext} → hero_512x512.webp\n"
            "Contoh: {parent}_{name}{ext} → textures_hero.webp"
        )
        form2.addRow("Pola nama hasil:", self.pattern_edit)
        pattern_hint = QLabel("Token: {name} {ext} {parent} {role} {w} {h} {date}")
        pattern_hint.setStyleSheet("color: gray; font-size: 11px;")
        pattern_hint.setWordWrap(True)
        form2.addRow(pattern_hint)
        left_lay.addWidget(grp_out)

        left_lay.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(left)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setMinimumWidth(370)
        split.addWidget(scroll)

        # ---------------- panel kanan (tabel & aksi) ----------------
        right = QWidget()
        rlay = QVBoxLayout(right)
        rlay.setContentsMargins(6, 0, 0, 0)
        rlay.setSpacing(8)

        toolbar = QHBoxLayout()
        self.btn_add_files = QPushButton("➕ Tambah File")
        self.btn_add_files.clicked.connect(self._add_files_dialog)
        self.btn_add_folder = QPushButton("📁 Tambah Folder")
        self.btn_add_folder.clicked.connect(self._add_folder_dialog)
        self.btn_remove = QPushButton("🗑 Hapus Terpilih")
        self.btn_remove.clicked.connect(self._remove_selected)
        self.btn_clear = QPushButton("Bersihkan")
        self.btn_clear.clicked.connect(self._clear_all)
        self.btn_preview = QPushButton("🔍 Preview")
        self.btn_preview.setEnabled(False)
        self.btn_preview.setToolTip(
            "Bandingkan gambar sebelum vs sesudah + skor SSIM.\n"
            "Bisa juga: double-click baris, klik kanan → Preview, atau tekan F3.\n"
            "Di dialog: zoom Fit/50%/75%/100%/150%/200%/400% atau Ctrl + scroll.")
        self.btn_preview.clicked.connect(self._preview_selected)
        self.btn_rename = QPushButton("✏️ Rename Hasil")
        self.btn_rename.setEnabled(False)
        self.btn_rename.setToolTip("Rename file hasil yang sudah jadi (atau klik kanan baris / F2).")
        self.btn_rename.clicked.connect(self._rename_selected)
        toolbar.addWidget(self.btn_add_files)
        toolbar.addWidget(self.btn_add_folder)
        toolbar.addWidget(self.btn_remove)
        toolbar.addWidget(self.btn_clear)
        toolbar.addWidget(self.btn_preview)
        toolbar.addWidget(self.btn_rename)
        toolbar.addStretch(1)
        hint = QLabel("atau tarik & lepas file/folder ke sini")
        hint.setStyleSheet("color: gray;")
        toolbar.addWidget(hint)
        rlay.addLayout(toolbar)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["File", "Dimensi", "Ukuran", "Est. VRAM", "Target", "Hasil", "Status"])
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setAcceptDrops(False)
        self.table.viewport().setAcceptDrops(False)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        hdr.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(4, 250)
        self.table.itemSelectionChanged.connect(self._update_preview_button)
        self.table.cellDoubleClicked.connect(lambda r, _c: self._preview_row(r))
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._table_context_menu)
        rename_action = QAction(self.table)
        rename_action.setShortcut(QKeySequence("F2"))
        rename_action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        rename_action.triggered.connect(self._rename_selected)
        self.table.addAction(rename_action)
        preview_action = QAction(self.table)
        preview_action.setShortcut(QKeySequence("F3"))
        preview_action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        preview_action.triggered.connect(self._preview_selected)
        self.table.addAction(preview_action)
        rlay.addWidget(self.table, 1)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        self.progress.setFormat(tr("Siap"))
        rlay.addWidget(self.progress)

        action = QHBoxLayout()
        self.summary_label = QLabel("Belum ada file.")
        self.summary_label.setStyleSheet("font-weight: 600;")
        action.addWidget(self.summary_label, 1)
        self.btn_open_out = QPushButton("📂 Buka Folder Output")
        self.btn_open_out.setEnabled(False)
        self.btn_open_out.clicked.connect(self._open_output_dir)
        self.btn_cancel = QPushButton("Batalkan")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self._cancel)
        self.btn_compress = QPushButton("▶ Kompres Semua")
        self.btn_compress.setObjectName("primary")
        self.btn_compress.setStyleSheet(
            "QPushButton#primary { font-weight: 700; padding: 7px 18px; }"
        )
        self.btn_compress.clicked.connect(self.start_compress)
        action.addWidget(self.btn_open_out)
        action.addWidget(self.btn_cancel)
        action.addWidget(self.btn_compress)
        rlay.addLayout(action)

        split.addWidget(right)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([390, 820])

        self._update_target_info()
        self._on_outmode_changed()

    # ---------------------------------------------------------- helpers
    def _is_lossless(self) -> bool:
        return self.preset_combo.currentData() == "lossless"

    def _set_quality(self, value: int) -> None:
        self.quality_slider.blockSignals(True)
        self.quality_slider.setValue(value)
        self.quality_slider.blockSignals(False)
        self.quality_value.setText(f"{value}%")

    def _on_preset_changed(self, *_args) -> None:
        key = self.preset_combo.currentData()
        if key == "balanced":
            self._set_quality(85)
        elif key == "lossless":
            self._set_quality(100)
        elif key == "max":
            self._set_quality(65)
        self.quality_slider.setEnabled(key != "lossless")
        self.quality_value.setEnabled(key != "lossless")
        self.refresh_hints()

    def _on_quality_changed(self, value: int) -> None:
        self.quality_value.setText(f"{value}%")
        if self.preset_combo.currentData() != "custom":
            self.preset_combo.blockSignals(True)
            idx = self.preset_combo.findData("custom")
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)
            self.preset_combo.blockSignals(False)
            self.quality_slider.setEnabled(True)
            self.quality_value.setEnabled(True)
        self.refresh_hints()

    def _update_target_info(self) -> None:
        key = self.target_combo.currentData()
        if key:
            self.target_info.setText(_fmt_preset_text(key))

    def _on_global_target_changed(self, *_args) -> None:
        self._update_target_info()
        idx = self.target_combo.currentIndex()
        for row in self.rows:
            row.combo.blockSignals(True)
            row.combo.setCurrentIndex(idx)
            row.combo.blockSignals(False)
        self.refresh_hints()

    def _on_outmode_changed(self, *_args) -> None:
        mode = self.outmode_combo.currentData()
        # simpan pilihan folder user sebelum pindah mode
        if self._outmode_prev == "folder":
            self._folder_path = self.outdir_edit.text().strip()
        self._outmode_prev = mode
        if mode == "default":
            self.outdir_edit.setText(str(settings.DEFAULT_OUTPUT_DIR))
            self.outdir_edit.setReadOnly(True)
            self.outdir_edit.setEnabled(True)
            self.outdir_browse.setEnabled(False)
        elif mode == "folder":
            self.outdir_edit.setReadOnly(False)
            self.outdir_edit.setEnabled(True)
            self.outdir_edit.setText(self._folder_path)
            self.outdir_browse.setEnabled(True)
        else:
            self.outdir_edit.setText("")
            self.outdir_edit.setReadOnly(True)
            self.outdir_edit.setEnabled(False)
            self.outdir_browse.setEnabled(False)
        self.backup_check.setEnabled(mode == "overwrite")
        self.refresh_hints()

    def _browse_outdir(self) -> None:
        start = self._folder_path or str(settings.DEFAULT_OUTPUT_DIR)
        d = QFileDialog.getExistingDirectory(self, "Pilih folder output", start)
        if d:
            self._folder_path = d
            self.outdir_edit.setText(d)

    def _set_status(self, row: CompressRow, text: str, color: str = "") -> None:
        row.status_item.setText(text)
        row.status_item.setToolTip(text)
        if color == "green":
            row.status_item.setForeground(QBrush(QColor(COLOR_GREEN)))
        elif color == "amber":
            row.status_item.setForeground(QBrush(QColor(COLOR_AMBER)))
        elif color == "red":
            row.status_item.setForeground(QBrush(QColor(COLOR_RED)))
        else:
            row.status_item.setData(Qt.ItemDataRole.ForegroundRole, None)

    # ---------------------------------------------------------- rows
    def _row_hint(self, row: CompressRow) -> tuple[str, str]:
        if row.info is None:
            return tr("❌ tidak bisa dibaca"), "red"
        target = row.combo.currentData()
        role_setting = self.role_combo.currentData()
        role = formats.resolve_role(role_setting, row.path)
        src_ext = Path(row.path).suffix.lower()
        lossless = self._is_lossless()
        if target == "auto":
            resolved = formats.resolve_target(src_ext, role, "auto", lossless)
        else:
            resolved = target
        msg = formats.validate_target(role, row.info.has_alpha, resolved, TOKTX_OK, lossless)
        if msg:
            return f"⚠️ {tr(msg)}", "amber"
        dw = formats.dimension_warning(row.info.width, row.info.height, resolved)
        if dw:
            return f"⚠️ {tr(dw)}", "amber"
        if (self.outmode_combo.currentData() == "overwrite"
                and formats.target_ext(resolved) != src_ext):
            return tr("⚠️ Ganti ekstensi di mode timpa: file asli tetap, hasil di sebelahnya"), "amber"
        if target == "auto":
            return tr("Siap → {short}", short=formats.t_short(resolved)), ""
        return tr("Siap"), ""

    def _refresh_vram_item(self, row: CompressRow) -> None:
        if row.info is None:
            row.vram_item.setText("—")
            row.vram_item.setToolTip("")
            return
        role = formats.resolve_role(self.role_combo.currentData(), row.path)
        vram, label = engine.estimate_vram(row.info, role)
        row.vram_item.setText(engine.human_bytes(vram))
        row.vram_item.setToolTip(tr(
            "Estimasi VRAM di Godot: {vram}\n"
            "Asumsi: Compress Mode VRAM Compressed (default) + mipmap: {label}.\n"
            "Nilai aktual tergantung setting Import Godot (High Quality → BC7 8bpp, "
            "Basis Universal, dll). UI/pixel art = RGBA8 uncompressed.",
            vram=engine.human_bytes(vram), label=label))

    def refresh_hints(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        for row in self.rows:
            self._refresh_vram_item(row)
            if row.result is None:
                text, col = self._row_hint(row)
                self._set_status(row, text, col)
        if self.rows and all(r.result is None for r in self.rows):
            self.summary_label.setText(tr("{n} file siap dikompres.", n=len(self.rows)))
            self.btn_open_out.setEnabled(False)

    def _on_row_target_changed(self, row: CompressRow) -> None:
        if row.result is None:
            text, col = self._row_hint(row)
            self._set_status(row, text, col)

    def add_paths(self, paths) -> int:
        if self.worker is not None and self.worker.isRunning():
            return 0
        files = engine.collect_images(paths)
        added = 0
        for f in files:
            path = os.path.abspath(f)
            if path in self._row_by_path:
                continue
            self._add_row(path)
            added += 1
        if added:
            self.refresh_hints()
        return added

    def _add_row(self, path: str) -> None:
        try:
            info: Optional[engine.ImageInfo] = engine.image_info(path)
            dims = f"{info.width} × {info.height}"
        except engine.EngineError:
            info = None
            dims = "?"
        try:
            size = os.path.getsize(path)
        except OSError:
            size = 0

        r = self.table.rowCount()
        self.table.insertRow(r)

        name_item = QTableWidgetItem(Path(path).name)
        role_hint = formats.detect_role(path)
        role_names = {"normal": "Normal Map", "data": "Data/Mask (linear)", "albedo": "Albedo/Color"}
        tip = path + f"\nRole terdeteksi: {role_names.get(role_hint, 'Albedo/Color')}"
        if info is not None and info.has_alpha:
            tip += "\nPunya alpha (transparansi)"
        name_item.setToolTip(tip)
        dims_item = QTableWidgetItem(dims)
        dims_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        size_item = QTableWidgetItem(engine.human_bytes(size))
        size_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        vram_item = QTableWidgetItem("—")
        vram_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        for it in (name_item, dims_item, size_item, vram_item):
            it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)

        combo = QComboBox()
        _fill_target_combo(combo)
        self._compact_combo(combo, 18)
        combo.setCurrentIndex(self.target_combo.currentIndex())
        combo.currentIndexChanged.connect(lambda _i, c=combo: self._on_row_combo_changed(c))

        result_item = QTableWidgetItem("—")
        result_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        result_item.setFlags(result_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        status_item = QTableWidgetItem("Siap")
        status_item.setFlags(status_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

        self.table.setItem(r, 0, name_item)
        self.table.setItem(r, 1, dims_item)
        self.table.setItem(r, 2, size_item)
        self.table.setItem(r, 3, vram_item)
        self.table.setCellWidget(r, 4, combo)
        self.table.setItem(r, 5, result_item)
        self.table.setItem(r, 6, status_item)

        row = CompressRow(path=path, info=info, size=size, vram_item=vram_item, combo=combo,
                          result_item=result_item, status_item=status_item)
        self.rows.append(row)
        self._row_by_path[path] = row
        self._refresh_vram_item(row)
        self._update_preview_button()

    def _on_row_combo_changed(self, combo: QComboBox) -> None:
        for row in self.rows:
            if row.combo is combo:
                self._on_row_target_changed(row)
                break

    def _add_files_dialog(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, tr("Pilih gambar"), str(Path.home()),
            tr("Gambar (*.png *.jpg *.jpeg *.webp *.bmp *.tga *.tif *.tiff);;Semua file (*)"))
        if files:
            self.add_paths(files)

    def _add_folder_dialog(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Pilih folder gambar", str(Path.home()))
        if d:
            n = self.add_paths([d])
            if n == 0:
                QMessageBox.information(self, APP_NAME, "Tidak ada gambar baru yang ditemukan di folder itu.")

    def _remove_selected(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        rows_sel = sorted({idx.row() for idx in self.table.selectionModel().selectedRows()}, reverse=True)
        for r in rows_sel:
            self.table.removeRow(r)
            if 0 <= r < len(self.rows):
                removed = self.rows.pop(r)
                self._row_by_path.pop(removed.path, None)
        self.refresh_hints()
        self._update_preview_button()

    def _clear_all(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        self.table.setRowCount(0)
        self.rows.clear()
        self._row_by_path.clear()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.progress.setFormat(tr("Siap"))
        self.summary_label.setText(tr("Belum ada file."))
        self.btn_open_out.setEnabled(False)
        self.last_out_dir = None
        self._update_preview_button()

    # ---------------------------------------------------------- proses
    def start_compress(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        if not self.rows:
            QMessageBox.information(
                self, APP_NAME,
                tr("Belum ada file. Tambah file/folder dulu atau tarik & lepas ke jendela ini."))
            return
        out_mode_ui = self.outmode_combo.currentData()
        if out_mode_ui == "default":
            out_mode, out_dir = "default", None
            try:
                settings.DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            except OSError as e:
                QMessageBox.warning(self, APP_NAME, tr("Folder default tidak bisa dibuat:\n{e}", e=e))
                return
        elif out_mode_ui == "folder":
            out_mode, out_dir = "folder", self.outdir_edit.text().strip()
            if not out_dir:
                QMessageBox.warning(self, APP_NAME, tr("Pilih folder output dulu."))
                return
        else:
            out_mode, out_dir = out_mode_ui, None
        if any(r.combo.currentData() in ("ktx2_etc1s", "ktx2_uastc") for r in self.rows) and not TOKTX_OK:
            QMessageBox.warning(
                self, APP_NAME,
                tr("ktx/toktx (KTX-Software) belum terpasang — opsi KTX2 tidak bisa dipakai.\n"
                   "Install KTX-Software dulu atau pilih format lain."))
            return
        role_setting = self.role_combo.currentData()
        lossless = self._is_lossless()
        if out_mode == "overwrite":
            n_conv = 0
            for row in self.rows:
                role = formats.resolve_role(role_setting, row.path)
                t = formats.resolve_target(Path(row.path).suffix.lower(), role,
                                           row.combo.currentData(), lossless)
                if formats.target_ext(t) != Path(row.path).suffix.lower():
                    n_conv += 1
            if n_conv:
                ans = QMessageBox.question(
                    self, APP_NAME,
                    tr("Mode 'Timpa file asli' + konversi format pada {n} file:\n\n"
                       "File asli TIDAK dihapus. Hasil konversi ditulis sebagai file baru di sebelahnya "
                       "(ekstensi berbeda), jadi referensi res:// di scene/material tetap aman.\n\nLanjut?",
                       n=n_conv),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if ans != QMessageBox.StandardButton.Yes:
                    return

        pattern = self.pattern_edit.text().strip() or "{name}{ext}"
        jobs = []
        for row in self.rows:
            opts = engine.CompressOptions(
                quality=self.quality_slider.value(),
                target=row.combo.currentData(),
                role=self.role_combo.currentData(),
                max_dim=self.maxdim_combo.currentData(),
                strip=self.strip_check.isChecked(),
                lossless=self._is_lossless(),
                output_mode=out_mode,
                output_dir=out_dir,
                backup=self.backup_check.isChecked(),
                suffix=self.suffix_edit.text().strip(),
                name_pattern=pattern,
            )
            jobs.append((row.path, opts))

        # cek bentrok nama output (mis. pola rename menghasilkan nama sama)
        seen_dest: dict[str, str] = {}
        collisions: dict[str, list[str]] = {}
        for row, (path, opts) in zip(self.rows, jobs):
            role = formats.resolve_role(opts.role, path)
            rt = formats.resolve_target(Path(path).suffix.lower(), role, opts.target, opts.lossless)
            dest = engine.output_path_for(path, rt, opts, role, row.info)
            key = str(dest)
            if key in seen_dest:
                collisions.setdefault(key, [seen_dest[key]]).append(Path(path).name)
            else:
                seen_dest[key] = Path(path).name
        if collisions:
            lines = []
            for dest, names in list(collisions.items())[:6]:
                lines.append(f"• {Path(dest).name} ← {', '.join(names)}")
            if len(collisions) > 6:
                lines.append(tr("… dan {n} lainnya", n=len(collisions) - 6))
            ans = QMessageBox.question(
                self, APP_NAME,
                tr("Beberapa file akan menulis ke nama output yang SAMA (pola rename/suffix):\n\n"
                   "{lines}\n\nFile yang diproses belakangan akan menimpa yang duluan. Lanjut?",
                   lines="\n".join(lines)),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if ans != QMessageBox.StandardButton.Yes:
                return

        for row in self.rows:
            row.result = None
            row.result_item.setText("—")
            self._set_status(row, tr("Menunggu"), "")

        self._done_count = 0
        self.progress.setRange(0, len(jobs))
        self.progress.setValue(0)
        self.progress.setFormat("%v / %m file")
        self.summary_label.setText(tr("Memproses 0 / {n} file…", n=len(jobs)))

        self.worker = workers.CompressWorker(jobs, parent=self)
        self.worker.one_done.connect(self._on_one_done)
        self.worker.all_done.connect(self._on_all_done)
        self.worker.finished.connect(self._on_worker_finished)
        self._set_running(True)
        self.worker.start()

    def _set_running(self, running: bool) -> None:
        for w in (self.btn_add_files, self.btn_add_folder, self.btn_remove, self.btn_clear,
                  self.btn_compress):
            w.setEnabled(not running)
        self.btn_cancel.setEnabled(running)
        self.preset_combo.setEnabled(not running)
        self.target_combo.setEnabled(not running)
        self.role_combo.setEnabled(not running)
        self.maxdim_combo.setEnabled(not running)
        self.strip_check.setEnabled(not running)
        self.outmode_combo.setEnabled(not running)
        if not running:
            self._on_outmode_changed()
            self.quality_slider.setEnabled(self.preset_combo.currentData() != "lossless")
        else:
            self.quality_slider.setEnabled(False)
            self.outdir_edit.setEnabled(False)
            self.outdir_browse.setEnabled(False)
            self.backup_check.setEnabled(False)
        self.suffix_edit.setEnabled(not running)
        for row in self.rows:
            row.combo.setEnabled(not running)

    def _cancel(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            self.btn_cancel.setEnabled(False)
            self.summary_label.setText(tr("Membatalkan…"))

    def _on_one_done(self, res: engine.JobResult) -> None:
        self._done_count += 1
        self.progress.setValue(self._done_count)
        row = self._row_by_path.get(str(res.src)) or self._row_by_path.get(os.path.abspath(str(res.src)))
        if row is None:
            return
        row.result = res
        if res.status == "ok":
            pct = round((res.before - res.after) * 100 / res.before) if res.before > 0 else 0
            row.result_item.setText(engine.human_bytes(res.after))
            row.result_item.setToolTip(tr(
                "{before} → {after} ({pct}% lebih kecil)\nOutput: {out}",
                before=engine.human_bytes(res.before), after=engine.human_bytes(res.after),
                pct=pct, out=res.out))
            self._set_status(row, tr("✅ Hemat {pct}%", pct=pct), "green")
            if res.out:
                self.last_out_dir = str(Path(res.out).parent)
        elif res.status == "skipped":
            row.result_item.setText("—")
            row.result_item.setToolTip("")
            self._set_status(row, tr("⏭ Dilewati — {msg}", msg=tr(res.message)), "amber")
        elif res.status == "cancelled":
            self._set_status(row, tr("⏹ Dibatalkan"), "")
        else:
            row.result_item.setText("—")
            row.result_item.setToolTip("")
            self._set_status(row, f"❌ {tr(res.message)}", "red")
        self.summary_label.setText(
            tr("Memproses {done} / {total} file…", done=self._done_count, total=self.progress.maximum()))
        self._update_preview_button()

    def _on_all_done(self, results: list) -> None:
        ok = [r for r in results if r.status == "ok"]
        skipped = [r for r in results if r.status == "skipped"]
        errors = [r for r in results if r.status == "error"]
        cancelled = [r for r in results if r.status == "cancelled"]
        before = sum(r.before for r in ok)
        after = sum(r.after for r in ok)
        if ok:
            pct = round((before - after) * 100 / before) if before > 0 else 0
            summary = tr("Selesai: {ok} berhasil · {before} → {after} (−{pct}%)",
                         ok=len(ok), before=engine.human_bytes(before),
                         after=engine.human_bytes(after), pct=pct)
        else:
            summary = tr("Selesai: tidak ada file yang berhasil dikompres.")
        extras = []
        if skipped:
            extras.append(tr("{n} dilewati", n=len(skipped)))
        if errors:
            extras.append(tr("{n} gagal", n=len(errors)))
        if cancelled:
            extras.append(tr("{n} dibatalkan", n=len(cancelled)))
        if extras:
            summary += " · " + ", ".join(extras)
        if ok:
            summary += tr("  ·  pilih baris → 🔍 Preview / F3 buat lihat SSIM")
        self.summary_label.setText(summary)
        self._set_running(False)
        self.btn_open_out.setEnabled(bool(self.last_out_dir and Path(self.last_out_dir).is_dir()))

    def _on_worker_finished(self) -> None:
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None

    def _open_output_dir(self) -> None:
        if self.last_out_dir and Path(self.last_out_dir).is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.last_out_dir))

    # ---------------------------------------------------------- preview
    def _selected_row_obj(self) -> Optional[CompressRow]:
        sel = self.table.selectionModel().selectedRows() if self.table.selectionModel() else []
        if not sel:
            return None
        r = sel[0].row()
        return self.rows[r] if 0 <= r < len(self.rows) else None

    @staticmethod
    def _can_preview(row: Optional[CompressRow]) -> bool:
        return bool(row and row.result and row.result.status == "ok"
                    and row.result.out and Path(row.result.out).exists())

    @staticmethod
    def _can_rename(row: Optional[CompressRow]) -> bool:
        return bool(row and row.result and row.result.status == "ok"
                    and row.result.out and Path(row.result.out).exists())

    def _update_preview_button(self) -> None:
        row = self._selected_row_obj()
        ok = self._can_preview(row)
        self.btn_preview.setEnabled(ok)
        self.btn_rename.setEnabled(self._can_rename(row))

    def _table_context_menu(self, pos) -> None:
        idx = self.table.indexAt(pos)
        if not idx.isValid() or not (0 <= idx.row() < len(self.rows)):
            return
        selected = {i.row() for i in self.table.selectionModel().selectedRows()}
        if idx.row() not in selected:
            self.table.selectRow(idx.row())
        row = self.rows[idx.row()]
        menu = QMenu(self)
        act_preview = menu.addAction(tr("🔍 Preview Sebelum/Sesudah"))
        act_preview.setEnabled(self._can_preview(row))
        act_preview.triggered.connect(lambda: self._preview_row(idx.row()))
        act_rename = menu.addAction(tr("✏️ Rename hasil…  (F2)"))
        act_rename.setEnabled(self._can_rename(row))
        act_rename.triggered.connect(self._rename_selected)
        menu.addSeparator()
        act_del = menu.addAction(tr("🗑 Hapus dari daftar"))
        act_del.triggered.connect(self._remove_selected)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _rename_selected(self) -> None:
        row = self._selected_row_obj()
        if row is None:
            QMessageBox.information(self, APP_NAME, tr("Pilih satu baris hasil dulu."))
            return
        if not self._can_rename(row):
            QMessageBox.information(
                self, APP_NAME,
                tr("Rename tersedia untuk hasil yang sudah berhasil dikompres."))
            return
        out = Path(row.result.out)
        new_name, ok = QInputDialog.getText(
            self, tr("Rename Hasil"),
            tr("Nama file baru (di {parent}):", parent=str(out.parent)),
            text=out.name)
        if not ok:
            return
        new_name = new_name.strip()
        if not new_name or "/" in new_name or "\\" in new_name:
            QMessageBox.warning(self, APP_NAME, tr("Nama file tidak valid."))
            return
        if not Path(new_name).suffix:
            new_name += out.suffix
        new_path = out.with_name(new_name)
        if new_path == out:
            return
        try:
            if new_path.exists():
                ans = QMessageBox.question(
                    self, APP_NAME,
                    tr("File '{name}' sudah ada di folder output. Timpa?", name=new_name),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if ans != QMessageBox.StandardButton.Yes:
                    return
                os.replace(out, new_path)
            else:
                out.rename(new_path)
        except OSError as e:
            QMessageBox.warning(self, APP_NAME, tr("Gagal rename:\n{e}", e=e))
            return
        row.result.out = str(new_path)
        pct = (round((row.result.before - row.result.after) * 100 / row.result.before)
               if row.result.before else 0)
        row.result_item.setToolTip(tr(
            "{before} → {after} ({pct}% lebih kecil)\nOutput: {out}",
            before=engine.human_bytes(row.result.before),
            after=engine.human_bytes(row.result.after), pct=pct, out=new_path))
        self.last_out_dir = str(new_path.parent)
        old_text = row.status_item.text()
        if "✏️" not in old_text:
            self._set_status(row, f"{old_text} · ✏️ {new_name}", "green")
        self._update_preview_button()

    def _preview_selected(self) -> None:
        row = self._selected_row_obj()
        if row is None:
            QMessageBox.information(self, APP_NAME, tr("Pilih satu baris dulu."))
            return
        self._preview_row(self.rows.index(row))

    def _preview_row(self, r: int) -> None:
        if not (0 <= r < len(self.rows)):
            return
        row = self.rows[r]
        if not (row.result and row.result.status == "ok" and row.result.out):
            QMessageBox.information(self, APP_NAME, tr("Preview tersedia setelah file selesai dikompres."))
            return
        if not Path(row.result.out).exists():
            QMessageBox.warning(
                self, APP_NAME,
                tr("File hasil tidak ditemukan:\n\n{path}\n\n"
                   "Kemungkinan sudah dipindah, di-rename, atau dihapus di luar aplikasi.\n"
                   "Kompres ulang file ini untuk menghasilkan file baru.",
                   path=row.result.out))
            return
        dlg = PreviewDialog(self, row.path, row.result.out,
                            row.result.before, row.result.after)
        dlg.exec()
        if dlg.ssim is not None:
            tip = row.result_item.toolTip()
            if "SSIM:" not in tip:
                row.result_item.setToolTip(f"{tip}\nSSIM: {dlg.ssim:.4f}")


class PreviewDialog(QDialog):
    """Dialog before/after dengan zoom + skor SSIM."""

    def __init__(self, parent, before_path: str, after_path: str,
                 before_size: int, after_size: int):
        super().__init__(parent)
        self.setWindowTitle(tr("Preview Sebelum / Sesudah"))
        self.resize(1120, 740)
        self.before_path = str(before_path)
        self.after_path = str(after_path)
        self.before_img, self.before_err = compare.load_image_with_error(before_path)
        self.after_img, self.after_err = compare.load_image_with_error(after_path)
        self._pms: dict[str, QPixmap] = {}
        self.ssim: Optional[float] = None
        self._syncing_scroll = False
        self._zoom_levels = [0.5, 0.75, 1.0, 1.5, 2.0, 4.0]

        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Zoom:"))
        self.zoom_combo = QComboBox()
        self.zoom_combo.addItem(tr("Fit"), 0.0)
        for val in self._zoom_levels:
            label = f"{int(val * 100)}%" if abs(val * 100 - round(val * 100)) < 1e-6 else f"{val * 100:.0f}%"
            self.zoom_combo.addItem(label, val)
        self.zoom_combo.currentIndexChanged.connect(self._apply_zoom)
        top.addWidget(self.zoom_combo)
        zoom_hint = QLabel(tr("Ctrl + scroll untuk zoom"))
        zoom_hint.setStyleSheet("color: gray;")
        top.addWidget(zoom_hint)
        self.ssim_label = QLabel()
        self.ssim_label.setWordWrap(True)
        top.addWidget(self.ssim_label, 1)
        lay.addLayout(top)

        panels = QHBoxLayout()
        for title_key, size, attr in (("Sebelum — {size}", before_size, "before"),
                                      ("Sesudah — {size}", after_size, "after")):
            box = QGroupBox(tr(title_key, size=engine.human_bytes(size)))
            bl = QVBoxLayout(box)
            scroll = QScrollArea()
            scroll.setWidgetResizable(False)
            scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label = QLabel()
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            scroll.setWidget(label)
            bl.addWidget(scroll)
            setattr(self, f"_{attr}_scroll", scroll)
            setattr(self, f"_{attr}_label", label)
            scroll.viewport().installEventFilter(self)
            panels.addWidget(box, 1)
        lay.addLayout(panels, 1)
        # sinkronkan scroll kiri & kanan (biar posisi crop sama)
        self._before_scroll.horizontalScrollBar().valueChanged.connect(
            lambda v: self._sync_scroll(self._before_scroll, self._after_scroll, v))
        self._before_scroll.verticalScrollBar().valueChanged.connect(
            lambda v: self._sync_scroll(self._before_scroll, self._after_scroll, v))
        self._after_scroll.horizontalScrollBar().valueChanged.connect(
            lambda v: self._sync_scroll(self._after_scroll, self._before_scroll, v))
        self._after_scroll.verticalScrollBar().valueChanged.connect(
            lambda v: self._sync_scroll(self._after_scroll, self._before_scroll, v))

        _translate_widget_tree(self)
        self._init_ssim()
        bottom = QHBoxLayout()
        bottom.addStretch(1)
        btn = QPushButton(tr("Tutup"))
        btn.clicked.connect(self.accept)
        bottom.addWidget(btn)
        lay.addLayout(bottom)
        QTimer.singleShot(0, self._apply_zoom)

    @staticmethod
    def _pil_to_pixmap(img) -> QPixmap:
        import io
        buf = io.BytesIO()
        img.save(buf, "PNG")
        pm = QPixmap()
        pm.loadFromData(buf.getvalue(), "PNG")
        return pm

    def _init_ssim(self) -> None:
        sides = (
            ("before", "Sebelum", self.before_img, self.before_err, self.before_path),
            ("after", "Sesudah", self.after_img, self.after_err, self.after_path),
        )
        for attr, _title, img, err, _path in sides:
            label = getattr(self, f"_{attr}_label")
            scroll = getattr(self, f"_{attr}_scroll")
            if img is not None:
                self._pms[attr] = self._pil_to_pixmap(img)
            else:
                # tampilkan pesan error yang jelas di panel yang gagal (bukan panel kosong)
                scroll.setWidgetResizable(True)
                label.setWordWrap(True)
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                label.setStyleSheet("color: #e0a020; padding: 20px;")
                label.setText(tr("⚠️ Gambar tidak bisa ditampilkan.\n\n{err}", err=err))

        if self.before_img is None or self.after_img is None:
            if self.before_img is None and self.after_img is None:
                msg = tr("⚠️ Sebelum: {b_err} · Sesudah: {a_err}",
                         b_err=self.before_err, a_err=self.after_err)
            elif self.after_img is None:
                msg = tr("⚠️ File hasil (sesudah) tidak bisa dibaca — SSIM tidak tersedia. {err}",
                         err=self.after_err)
            else:
                msg = tr("⚠️ File sumber (sebelum) tidak bisa dibaca — SSIM tidak tersedia. {err}",
                         err=self.before_err)
            self.ssim_label.setText(msg)
            return

        score = compare.compute_ssim(self.before_img, self.after_img)
        self.ssim = score
        dims_b = f"{self.before_img.width}×{self.before_img.height}"
        dims_a = f"{self.after_img.width}×{self.after_img.height}"
        if score is not None:
            if score >= 0.995:
                note = tr("identik/nyaris identik")
            elif score >= 0.97:
                note = tr("bagus")
            elif score >= 0.90:
                note = tr("terlihat beda — cek visual")
            else:
                note = tr("kualitas turun signifikan")
            self.ssim_label.setText(tr("SSIM: {score} ({note}) · {dims}",
                                       score=f"{score:.4f}", note=note,
                                       dims=f"{dims_b} → {dims_a}"))
        else:
            self.ssim_label.setText(tr("Dimensi: {dims}", dims=f"{dims_b} → {dims_a}"))

    def _sync_scroll(self, src: QScrollArea, dst: QScrollArea, _value: int) -> None:
        if self._syncing_scroll:
            return
        self._syncing_scroll = True
        try:
            dst.horizontalScrollBar().setValue(src.horizontalScrollBar().value())
            dst.verticalScrollBar().setValue(src.verticalScrollBar().value())
        finally:
            self._syncing_scroll = False

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Wheel:
            mods = event.modifiers() if hasattr(event, "modifiers") else Qt.KeyboardModifier.NoModifier
            if mods & Qt.KeyboardModifier.ControlModifier:
                delta = 1 if event.angleDelta().y() > 0 else -1
                self._step_zoom(delta)
                return True
        return super().eventFilter(obj, event)

    def _step_zoom(self, delta: int) -> None:
        cur = float(self.zoom_combo.currentData())
        if cur <= 0.0:
            new_val = 1.0 if delta > 0 else 0.5
        else:
            if delta > 0:
                candidates = [v for v in self._zoom_levels if v > cur + 1e-6]
                new_val = candidates[0] if candidates else self._zoom_levels[-1]
            else:
                candidates = [v for v in self._zoom_levels if v < cur - 1e-6]
                new_val = candidates[-1] if candidates else self._zoom_levels[0]
        idx = self.zoom_combo.findData(new_val)
        if idx >= 0:
            self.zoom_combo.setCurrentIndex(idx)  # memicu _apply_zoom

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        combo = getattr(self, "zoom_combo", None)
        if combo is not None and float(combo.currentData()) <= 0.0 and self._pms:
            self._apply_zoom()

    def _apply_zoom(self, *_args) -> None:
        if not self._pms:
            return
        val = float(self.zoom_combo.currentData())
        for attr, img in (("before", self.before_img), ("after", self.after_img)):
            if attr not in self._pms or img is None:
                continue
            scroll = getattr(self, f"_{attr}_scroll")
            label = getattr(self, f"_{attr}_label")
            if val <= 0.0:
                vw = max(160, scroll.viewport().width() - 8)
                vh = max(160, scroll.viewport().height() - 8)
                scale = min(vw / img.width, vh / img.height, 8.0)
            else:
                scale = val
            scale = max(0.05, min(scale, 8192 / max(img.width, img.height)))
            pm = self._pms[attr]
            if abs(scale - 1.0) < 1e-6:
                scaled = pm
            else:
                scaled = pm.scaled(max(1, int(pm.width() * scale)),
                                   max(1, int(pm.height() * scale)),
                                   Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)
            label.setPixmap(scaled)
            label.resize(scaled.size())


# ===========================================================================
# Tab PDF
# ===========================================================================


class PdfToJpgPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker: Optional[workers.PdfWorker] = None
        self.last_out_dir: Optional[str] = None
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        bar = QHBoxLayout()
        self.btn_add = QPushButton("➕ Tambah PDF")
        self.btn_add.clicked.connect(self._add_dialog)
        self.btn_del = QPushButton("🗑 Hapus Terpilih")
        self.btn_del.clicked.connect(self._remove_selected)
        self.btn_clear = QPushButton("Bersihkan")
        self.btn_clear.clicked.connect(self._clear)
        bar.addWidget(self.btn_add)
        bar.addWidget(self.btn_del)
        bar.addWidget(self.btn_clear)
        bar.addStretch(1)
        hint = QLabel("atau tarik & lepas file PDF ke sini")
        hint.setStyleSheet("color: gray;")
        bar.addWidget(hint)
        lay.addLayout(bar)

        self.list = QListWidget()
        self.list.setAcceptDrops(False)
        self.list.viewport().setAcceptDrops(False)
        self.list.setAlternatingRowColors(True)
        lay.addWidget(self.list, 1)

        grp = QGroupBox(tr("Pengaturan PDF → JPG  ·  output: {path}/<nama-pdf>/",
                           path=_pretty_home(settings.DEFAULT_OUTPUT_DIR)))
        grid = QGridLayout(grp)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)

        grid.addWidget(QLabel("DPI:"), 0, 0)
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 600)
        self.dpi_spin.setSingleStep(25)
        self.dpi_spin.setValue(150)
        self.dpi_spin.setSuffix(" DPI")
        self.dpi_spin.setToolTip("Resolusi render. 100–150 untuk referensi, 200–300 kalau teks harus tajam.")
        grid.addWidget(self.dpi_spin, 0, 1)

        grid.addWidget(QLabel("Kualitas JPG:"), 0, 2)
        qrow = QHBoxLayout()
        self.quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.quality_slider.setRange(40, 100)
        self.quality_slider.setValue(85)
        self.quality_value = QLabel("85")
        self.quality_value.setMinimumWidth(28)
        self.quality_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.quality_slider.valueChanged.connect(lambda v: self.quality_value.setText(str(v)))
        qrow.addWidget(self.quality_slider, 1)
        qrow.addWidget(self.quality_value)
        grid.addLayout(qrow, 0, 3)

        grid.addWidget(QLabel("Max KB / halaman:"), 1, 0)
        self.maxkb_spin = QSpinBox()
        self.maxkb_spin.setRange(0, 5000)
        self.maxkb_spin.setSingleStep(25)
        self.maxkb_spin.setValue(200)
        self.maxkb_spin.setSuffix(" KB")
        self.maxkb_spin.setSpecialValueText("Tanpa batas")
        self.maxkb_spin.setToolTip("0 = tanpa batas. Kalau diisi, tiap halaman di-resize/di-kompres sampai ≤ target.")
        grid.addWidget(self.maxkb_spin, 1, 1)

        grid.addWidget(QLabel("Halaman:"), 1, 2)
        self.pages_edit = QLineEdit()
        self.pages_edit.setPlaceholderText("semua (contoh: 1-3,5)")
        grid.addWidget(self.pages_edit, 1, 3)
        grid.setColumnStretch(3, 1)

        lay.addWidget(grp)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        lay.addWidget(self.progress)

        act = QHBoxLayout()
        self.status_label = QLabel("Belum ada PDF.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("font-weight: 600;")
        act.addWidget(self.status_label, 1)
        self.btn_open = QPushButton("📂 Buka Folder Output")
        self.btn_open.setEnabled(False)
        self.btn_open.clicked.connect(self._open_out)
        self.btn_cancel = QPushButton("Batalkan")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self._cancel)
        self.btn_run = QPushButton("▶ Konversi ke JPG")
        self.btn_run.setObjectName("primary")
        self.btn_run.setStyleSheet("QPushButton#primary { font-weight: 700; padding: 7px 18px; }")
        self.btn_run.clicked.connect(self.start)
        act.addWidget(self.btn_open)
        act.addWidget(self.btn_cancel)
        act.addWidget(self.btn_run)
        lay.addLayout(act)

    def add_pdfs(self, paths) -> int:
        if self.worker is not None and self.worker.isRunning():
            return 0
        added = 0
        existing = {self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())}
        for p in engine.collect_pdfs(paths):
            ap = os.path.abspath(p)
            if ap in existing:
                continue
            existing.add(ap)
            try:
                pages = engine.pdf_page_count(ap)
                pinfo = tr("{pages} halaman", pages=pages)
            except engine.EngineError:
                pages = None
                pinfo = tr("? halaman")
            try:
                size = os.path.getsize(ap)
            except OSError:
                size = 0
            item = QListWidgetItem(tr("{name} — {pinfo} ({size})",
                                      name=Path(ap).name, pinfo=pinfo,
                                      size=engine.human_bytes(size)))
            item.setData(Qt.ItemDataRole.UserRole, (ap, pages))
            item.setToolTip(ap)
            self.list.addItem(item)
            added += 1
        if added:
            self.status_label.setText(tr("{n} PDF siap dikonversi.", n=self.list.count()))
            self.btn_open.setEnabled(False)
        return added

    def _add_dialog(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, tr("Pilih PDF"), str(Path.home()), tr("PDF (*.pdf);;Semua file (*)"))
        if files:
            self.add_pdfs(files)

    def _remove_selected(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        for item in self.list.selectedItems():
            self.list.takeItem(self.list.row(item))

    def _clear(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        self.list.clear()
        self.status_label.setText(tr("Belum ada PDF."))
        self.btn_open.setEnabled(False)
        self.last_out_dir = None

    def _set_running(self, running: bool) -> None:
        for w in (self.btn_add, self.btn_del, self.btn_clear, self.btn_run):
            w.setEnabled(not running)
        self.dpi_spin.setEnabled(not running)
        self.quality_slider.setEnabled(not running)
        self.maxkb_spin.setEnabled(not running)
        self.pages_edit.setEnabled(not running)
        self.btn_cancel.setEnabled(running)

    def start(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        if self.list.count() == 0:
            QMessageBox.information(self, APP_NAME, tr("Belum ada PDF. Tambah PDF dulu."))
            return
        self._set_running(True)
        self.progress.setRange(0, self.list.count())
        self.progress.setValue(0)
        self.status_label.setText(tr("Memproses…"))
        jobs = []
        for i in range(self.list.count()):
            item = self.list.item(i)
            path, _pages = item.data(Qt.ItemDataRole.UserRole)
            opts = engine.PdfRenderOptions(
                dpi=self.dpi_spin.value(),
                quality=self.quality_slider.value(),
                max_kb=self.maxkb_spin.value(),
                pages=self.pages_edit.text().strip(),
                out_dir=str(settings.DEFAULT_OUTPUT_DIR / Path(path).stem),
            )
            jobs.append((path, opts))
        self._done = 0
        self._total_files = 0
        self._total_bytes = 0
        self.worker = workers.PdfWorker(jobs, parent=self)
        self.worker.one_done.connect(self._on_one_done)
        self.worker.all_done.connect(self._on_all_done)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_one_done(self, res: engine.PdfRenderResult) -> None:
        self._done += 1
        self.progress.setValue(self._done)
        # cari item yang cocok
        for i in range(self.list.count()):
            item = self.list.item(i)
            path, _ = item.data(Qt.ItemDataRole.UserRole)
            if path == res.pdf:
                base = item.text().split("  →  ")[0].split("  ❌  ")[0]
                if res.ok:
                    item.setText(tr("{base}  →  ✅ {n} hal, {size}", base=base,
                                    n=len(res.files), size=engine.human_bytes(res.total_bytes)))
                    self._total_files += len(res.files)
                    self._total_bytes += res.total_bytes
                    self.last_out_dir = res.out_dir
                else:
                    item.setText(f"{base}  ❌  {res.message}")
                    item.setToolTip(f"{path}\nError: {res.message}")
                break

    def _on_all_done(self, results: list) -> None:
        ok = [r for r in results if r.ok]
        fail = [r for r in results if not r.ok and r.message != "Dibatalkan"]
        self._set_running(False)
        if ok:
            self.status_label.setText(
                tr("Selesai: {n} PDF, {pages} halaman, total {size}",
                   n=len(ok), pages=self._total_files, size=engine.human_bytes(self._total_bytes))
                + (f" · {tr('{n} gagal', n=len(fail))}" if fail else ""))
        else:
            self.status_label.setText(tr("Selesai: tidak ada PDF yang berhasil dikonversi."))
        self.btn_open.setEnabled(bool(self.last_out_dir and Path(self.last_out_dir).is_dir()))

    def _on_worker_finished(self) -> None:
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None

    def _cancel(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            self.btn_cancel.setEnabled(False)
            self.status_label.setText(tr("Membatalkan…"))

    def _open_out(self) -> None:
        if self.last_out_dir and Path(self.last_out_dir).is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.last_out_dir))


class ImagesToPdfPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker: Optional[workers.ImagesToPdfWorker] = None
        self._build_ui()

    def _build_ui(self) -> None:
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        bar = QHBoxLayout()
        self.btn_add = QPushButton("➕ Tambah Gambar")
        self.btn_add.clicked.connect(self._add_dialog)
        self.btn_del = QPushButton("🗑 Hapus Terpilih")
        self.btn_del.clicked.connect(self._remove_selected)
        self.btn_up = QPushButton("↑ Naik")
        self.btn_up.clicked.connect(lambda: self._move(-1))
        self.btn_down = QPushButton("↓ Turun")
        self.btn_down.clicked.connect(lambda: self._move(1))
        self.btn_clear = QPushButton("Bersihkan")
        self.btn_clear.clicked.connect(self._clear)
        for b in (self.btn_add, self.btn_del, self.btn_up, self.btn_down, self.btn_clear):
            bar.addWidget(b)
        bar.addStretch(1)
        hint = QLabel("urutan = urutan halaman PDF (tarik gambar ke sini juga bisa)")
        hint.setStyleSheet("color: gray;")
        bar.addWidget(hint)
        lay.addLayout(bar)

        self.list = QListWidget()
        self.list.setAcceptDrops(False)
        self.list.viewport().setAcceptDrops(False)
        self.list.setAlternatingRowColors(True)
        lay.addWidget(self.list, 1)

        grp = QGroupBox("Pengaturan Gambar → PDF")
        row = QHBoxLayout(grp)
        row.addWidget(QLabel("Kualitas:"))
        self.quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.quality_slider.setRange(40, 100)
        self.quality_slider.setValue(85)
        self.quality_slider.setMaximumWidth(260)
        self.quality_value = QLabel("85")
        self.quality_value.setMinimumWidth(28)
        self.quality_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.quality_slider.valueChanged.connect(lambda v: self.quality_value.setText(str(v)))
        row.addWidget(self.quality_slider)
        row.addWidget(self.quality_value)
        row.addStretch(1)
        hint2 = QLabel("Output: satu file PDF (dipilih saat klik tombol)")
        hint2.setStyleSheet("color: gray;")
        row.addWidget(hint2)
        lay.addWidget(grp)

        act = QHBoxLayout()
        self.status_label = QLabel("Belum ada gambar.")
        self.status_label.setWordWrap(True)
        self.status_label.setStyleSheet("font-weight: 600;")
        act.addWidget(self.status_label, 1)
        self.btn_run = QPushButton("📄 Buat PDF…")
        self.btn_run.setObjectName("primary")
        self.btn_run.setStyleSheet("QPushButton#primary { font-weight: 700; padding: 7px 18px; }")
        self.btn_run.clicked.connect(self.start)
        act.addWidget(self.btn_run)
        lay.addLayout(act)

    def add_images(self, paths) -> int:
        if self.worker is not None and self.worker.isRunning():
            return 0
        added = 0
        existing = {self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())}
        for f in engine.collect_images(paths):
            ap = os.path.abspath(f)
            if ap in existing:
                continue
            existing.add(ap)
            try:
                info = engine.image_info(ap)
                dims = f"{info.width}×{info.height}"
            except engine.EngineError:
                dims = "?"
            try:
                size = os.path.getsize(ap)
            except OSError:
                size = 0
            item = QListWidgetItem(tr("{name} — {dims} ({size})", name=Path(ap).name,
                                      dims=dims, size=engine.human_bytes(size)))
            item.setData(Qt.ItemDataRole.UserRole, ap)
            item.setToolTip(ap)
            self.list.addItem(item)
            added += 1
        if added:
            self.status_label.setText(tr("{n} gambar · urutan = halaman PDF.", n=self.list.count()))
        return added

    def _add_dialog(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, "Pilih gambar", str(Path.home()),
            "Gambar (*.png *.jpg *.jpeg *.webp *.bmp *.tga *.tif *.tiff);;Semua file (*)")
        if files:
            self.add_images(files)

    def _remove_selected(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        for item in self.list.selectedItems():
            self.list.takeItem(self.list.row(item))
        self.status_label.setText(tr("{n} gambar · urutan = halaman PDF.", n=self.list.count()))

    def _move(self, delta: int) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        row = self.list.currentRow()
        new = row + delta
        if row < 0 or new < 0 or new >= self.list.count():
            return
        item = self.list.takeItem(row)
        self.list.insertItem(new, item)
        self.list.setCurrentRow(new)

    def _clear(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        self.list.clear()
        self.status_label.setText(tr("Belum ada gambar."))

    def _set_running(self, running: bool) -> None:
        for w in (self.btn_add, self.btn_del, self.btn_up, self.btn_down, self.btn_clear, self.btn_run):
            w.setEnabled(not running)
        self.quality_slider.setEnabled(not running)

    def start(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        if self.list.count() == 0:
            QMessageBox.information(self, APP_NAME, tr("Belum ada gambar. Tambah gambar dulu."))
            return
        images = [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count())]
        first = Path(images[0])
        try:
            settings.DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        suggested = str(settings.DEFAULT_OUTPUT_DIR / (first.stem + ".pdf"))
        out_pdf, _ = QFileDialog.getSaveFileName(
            self, tr("Simpan PDF"), suggested, tr("PDF (*.pdf)"))
        if not out_pdf:
            return
        if not out_pdf.lower().endswith(".pdf"):
            out_pdf += ".pdf"
        self._set_running(True)
        self.status_label.setText(tr("Membuat PDF…"))
        self.worker = workers.ImagesToPdfWorker(images, out_pdf, self.quality_slider.value(), parent=self)
        self.worker.done.connect(self._on_done)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_done(self, ok: bool, path_or_msg: str, size: int) -> None:
        self._set_running(False)
        if ok:
            self.status_label.setText(tr("✅ Tersimpan: {path} ({size})",
                                         path=path_or_msg, size=engine.human_bytes(size)))
            self.status_label.setToolTip(path_or_msg)
        else:
            self.status_label.setText(tr("❌ Gagal: {msg}", msg=path_or_msg))
            QMessageBox.warning(self, APP_NAME, tr("Gagal membuat PDF:\n{msg}", msg=path_or_msg))

    def _on_worker_finished(self) -> None:
        if self.worker is not None:
            self.worker.deleteLater()
            self.worker = None


class PdfTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        self.inner = QTabWidget()
        self.pdf_to_jpg = PdfToJpgPanel()
        self.images_to_pdf = ImagesToPdfPanel()
        self.inner.addTab(self.pdf_to_jpg, "📄 PDF → JPG")
        self.inner.addTab(self.images_to_pdf, "🖼️ Gambar → PDF")
        lay.addWidget(self.inner)

    def handle_drop(self, paths: list[str]) -> None:
        pdfs = engine.collect_pdfs(paths)
        images = engine.collect_images(paths)
        if pdfs:
            self.pdf_to_jpg.add_pdfs(pdfs)
            self.inner.setCurrentIndex(0)
        if images:
            self.images_to_pdf.add_images(images)
            if not pdfs:
                self.inner.setCurrentIndex(1)


# ===========================================================================
# Main window
# ===========================================================================


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._tools_label = None
        self.resize(1200, 760)
        self.setMinimumSize(940, 600)
        self.setAcceptDrops(True)

        icon_path = APP_DIR / "assets" / "icon.svg"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        state = settings.load_settings()
        i18n.set_language(state.get("language", "id"))
        self._build_ui()
        self._apply_state(state)

    def _build_ui(self) -> None:
        self.setWindowTitle(tr("TexShrink — Texture Optimizer untuk Godot"))

        central = QWidget(self)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(8, 4, 8, 0)
        outer.setSpacing(4)

        header = QHBoxLayout()
        header.addStretch(1)
        lang_lbl = QLabel("🌐 " + tr("Bahasa / Language:"))
        header.addWidget(lang_lbl)
        self.lang_combo = QComboBox()
        for code, label in i18n.LANGUAGES:
            self.lang_combo.addItem(label, code)
        self.lang_combo.blockSignals(True)
        idx = self.lang_combo.findData(i18n.get_language())
        if idx >= 0:
            self.lang_combo.setCurrentIndex(idx)
        self.lang_combo.blockSignals(False)
        self.lang_combo.setToolTip("Language / Bahasa")
        self.lang_combo.currentIndexChanged.connect(self._on_language_changed)
        header.addWidget(self.lang_combo)
        outer.addLayout(header)

        self.tabs = QTabWidget()
        self.compress_tab = CompressTab()
        self.pdf_tab = PdfTab()
        self.guide_tab = QTextBrowser()
        self.guide_tab.setOpenExternalLinks(True)
        self.guide_tab.setHtml(formats.guide_html())
        self.guide_tab.setStyleSheet("QTextBrowser { padding: 8px; }")
        self.guide_tab.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tabs.addTab(self.compress_tab, "🖼️ Kompres Gambar")
        self.tabs.addTab(self.pdf_tab, "📄 PDF")
        self.tabs.addTab(self.guide_tab, tr("📖 Panduan / Mark"))
        outer.addWidget(self.tabs, 1)
        self.setCentralWidget(central)

        # terjemahkan teks statis widget (label, tombol, header, tooltip, dll.)
        _translate_widget_tree(central)

        if self._tools_label is None:
            self._tools_label = QLabel()
            self._tools_label.setStyleSheet("padding: 2px 8px; color: gray;")
            self.statusBar().addPermanentWidget(self._tools_label)
        self._update_tools_label()

    def _update_tools_label(self) -> None:
        missing = [t for t, ok in TOOLS.items() if not ok and t in engine.REQUIRED_TOOLS]
        if missing:
            text = tr("⚠️ Tool belum terpasang: {missing}", missing=", ".join(missing))
        else:
            present = [t for t, ok in TOOLS.items() if ok]
            text = tr("✅ Tool siap: {tools}", tools=" · ".join(present))
        text += (tr("  |  KTX2 export: ✅ ktx/toktx aktif") if TOKTX_OK
                 else tr("  |  KTX2 export: ❌ ktx/toktx belum terpasang"))
        self._tools_label.setText(text)

    def _any_worker_running(self) -> bool:
        ct = getattr(self, "compress_tab", None)
        pt = getattr(self, "pdf_tab", None)
        ws = []
        if ct is not None:
            ws.append(getattr(ct, "worker", None))
        if pt is not None:
            ws.append(getattr(pt.pdf_to_jpg, "worker", None))
            ws.append(getattr(pt.images_to_pdf, "worker", None))
        return any(w is not None and w.isRunning() for w in ws)

    def _on_language_changed(self, *_args) -> None:
        code = self.lang_combo.currentData()
        if not code or code == i18n.get_language():
            return
        if self._any_worker_running():
            self.lang_combo.blockSignals(True)
            idx = self.lang_combo.findData(i18n.get_language())
            if idx >= 0:
                self.lang_combo.setCurrentIndex(idx)
            self.lang_combo.blockSignals(False)
            QMessageBox.information(
                self, APP_NAME,
                tr("Tunggu proses selesai sebelum mengganti bahasa."))
            return
        state = self._collect_state()
        state["language"] = code
        i18n.set_language(code)
        settings.save_settings(state)
        old = self.takeCentralWidget()
        if old is not None:
            old.setParent(None)
            old.deleteLater()
        self._build_ui()
        self._apply_state(state)

    # ---------------- state persistence ----------------
    def _collect_state(self) -> dict:
        ct = self.compress_tab
        p = self.pdf_tab.pdf_to_jpg
        ip = self.pdf_tab.images_to_pdf
        return {
            "version": 1,
            "language": i18n.get_language(),
            "preset": ct.preset_combo.currentData(),
            "quality": ct.quality_slider.value(),
            "target": ct.target_combo.currentData(),
            "role": ct.role_combo.currentData(),
            "max_dim": ct.maxdim_combo.currentData(),
            "strip": ct.strip_check.isChecked(),
            "output_mode": ct.outmode_combo.currentData(),
            "outdir": (ct.outdir_edit.text().strip()
                       if ct.outmode_combo.currentData() == "folder"
                       else ct._folder_path),
            "backup": ct.backup_check.isChecked(),
            "suffix": ct.suffix_edit.text(),
            "name_pattern": ct.pattern_edit.text().strip() or "{name}{ext}",
            "pdf_dpi": p.dpi_spin.value(),
            "pdf_quality": p.quality_slider.value(),
            "pdf_max_kb": p.maxkb_spin.value(),
            "pdf_pages": p.pages_edit.text(),
            "img_pdf_quality": ip.quality_slider.value(),
            "geometry": bytes(self.saveGeometry().toBase64()).decode("ascii"),
        }

    def _save_state(self) -> None:
        try:
            settings.save_settings(self._collect_state())
        except Exception:
            pass

    def _apply_state(self, state: dict) -> None:
        if not isinstance(state, dict) or not state:
            return
        ct = self.compress_tab

        def set_combo(combo: QComboBox, value) -> None:
            idx = combo.findData(value)
            if idx >= 0:
                combo.blockSignals(True)
                combo.setCurrentIndex(idx)
                combo.blockSignals(False)

        if hasattr(self, "lang_combo"):
            set_combo(self.lang_combo, state.get("language", i18n.get_language()))
        set_combo(ct.preset_combo, state.get("preset", "balanced"))
        try:
            q = int(state.get("quality", 85))
        except (TypeError, ValueError):
            q = 85
        ct.quality_slider.blockSignals(True)
        ct.quality_slider.setValue(max(ct.quality_slider.minimum(),
                                       min(ct.quality_slider.maximum(), q)))
        ct.quality_slider.blockSignals(False)
        ct.quality_value.setText(f"{ct.quality_slider.value()}%")
        ct.quality_slider.setEnabled(ct.preset_combo.currentData() != "lossless")
        ct.quality_value.setEnabled(ct.preset_combo.currentData() != "lossless")
        set_combo(ct.target_combo, state.get("target", "auto"))
        ct._update_target_info()
        set_combo(ct.role_combo, state.get("role", "auto"))
        try:
            maxdim = int(state.get("max_dim", 0))
        except (TypeError, ValueError):
            maxdim = 0
        set_combo(ct.maxdim_combo, maxdim)
        ct.strip_check.setChecked(bool(state.get("strip", True)))
        ct._folder_path = str(state.get("outdir", "") or "")
        set_combo(ct.outmode_combo, state.get("output_mode", "default"))
        ct.backup_check.setChecked(bool(state.get("backup", True)))
        ct.suffix_edit.setText(str(state.get("suffix", "") or ""))
        ct.pattern_edit.setText(str(state.get("name_pattern", "{name}{ext}") or "{name}{ext}"))
        ct._on_outmode_changed()
        for row in ct.rows:
            row.combo.setCurrentIndex(ct.target_combo.currentIndex())
        ct.refresh_hints()

        p = self.pdf_tab.pdf_to_jpg
        try:
            p.dpi_spin.setValue(int(state.get("pdf_dpi", 150)))
            p.quality_slider.setValue(int(state.get("pdf_quality", 85)))
            p.maxkb_spin.setValue(int(state.get("pdf_max_kb", 200)))
        except (TypeError, ValueError):
            pass
        p.pages_edit.setText(str(state.get("pdf_pages", "") or ""))
        try:
            self.pdf_tab.images_to_pdf.quality_slider.setValue(
                int(state.get("img_pdf_quality", 85)))
        except (TypeError, ValueError):
            pass
        geo = state.get("geometry")
        if isinstance(geo, str) and geo:
            try:
                self.restoreGeometry(QByteArray.fromBase64(geo.encode("ascii")))
            except Exception:
                pass

    def closeEvent(self, event) -> None:
        self._save_state()
        super().closeEvent(event)

    # ---------------- drag & drop ----------------
    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event) -> None:
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if not paths:
            return
        self.handle_open_paths(paths)
        event.acceptProposedAction()

    def handle_open_paths(self, paths: list[str]) -> None:
        idx = self.tabs.currentIndex()
        if idx == 1:
            self.pdf_tab.handle_drop(paths)
            return
        if idx == 0:
            n = self.compress_tab.add_paths(paths)
            if n == 0:
                pdfs = engine.collect_pdfs(paths)
                if pdfs:
                    self.pdf_tab.handle_drop(paths)
                    self.tabs.setCurrentIndex(1)
            return
        # dari tab Panduan: rute berdasarkan isi
        pdfs = engine.collect_pdfs(paths)
        images = engine.collect_images(paths)
        if images:
            self.compress_tab.add_paths(paths)
            self.tabs.setCurrentIndex(0)
        elif pdfs:
            self.pdf_tab.handle_drop(paths)
            self.tabs.setCurrentIndex(1)


def main() -> int:
    QApplication.setApplicationName(APP_NAME)
    QApplication.setOrganizationName("TexShrink")
    app = QApplication(sys.argv)
    app.setDesktopFileName("texshrink")
    icon_path = APP_DIR / "assets" / "icon.svg"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    win = MainWindow()
    app.aboutToQuit.connect(win._save_state)
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if args:
        win.tabs.setCurrentIndex(0)
        win.handle_open_paths(args)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
