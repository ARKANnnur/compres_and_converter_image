"""workers.py — QThread workers untuk batch compress gambar, PDF, dan gambar→PDF."""
from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Sequence

from PySide6.QtCore import QThread, Signal

import engine


class CompressWorker(QThread):
    """Jalankan batas proses kompresi paralel di background."""
    one_done = Signal(object)   # engine.JobResult
    all_done = Signal(object)

    def __init__(self, jobs: Sequence[tuple[str, engine.CompressOptions]],
                 max_workers: int = 0, parent=None):
        super().__init__(parent)
        self.jobs = list(jobs)
        self.cancel_event = threading.Event()
        self.max_workers = max_workers or min(4, max(1, (os.cpu_count() or 2)))

    def cancel(self) -> None:
        self.cancel_event.set()

    def run(self) -> None:
        results: list[engine.JobResult] = []

        def work(src: str, opts: engine.CompressOptions) -> engine.JobResult:
            if self.cancel_event.is_set():
                return engine.JobResult(src=str(src), status="cancelled", message="Dibatalkan")
            try:
                return engine.process_image(src, opts, cancel_event=self.cancel_event)
            except Exception as e:  # jangan biarkan thread mati diam-diam
                return engine.JobResult(src=str(src), status="error",
                                        message=f"{type(e).__name__}: {e}")

        with ThreadPoolExecutor(max_workers=self.max_workers) as ex:
            futs = [ex.submit(work, s, o) for s, o in self.jobs]
            for fut in as_completed(futs):
                r = fut.result()
                results.append(r)
                self.one_done.emit(r)
        self.all_done.emit(results)


class PdfWorker(QThread):
    """PDF → JPG, satu PDF per job (berurutan)."""
    one_done = Signal(object)   # engine.PdfRenderResult
    all_done = Signal(object)

    def __init__(self, jobs: Sequence[tuple[str, engine.PdfRenderOptions]], parent=None):
        super().__init__(parent)
        self.jobs = list(jobs)
        self.cancelled = threading.Event()

    def cancel(self) -> None:
        self.cancelled.set()

    def run(self) -> None:
        results: list[engine.PdfRenderResult] = []
        for pdf, opts in self.jobs:
            if self.cancelled.is_set():
                r = engine.PdfRenderResult(pdf=str(pdf), ok=False, message="Dibatalkan")
            else:
                try:
                    r = engine.pdf_to_jpg(pdf, opts)
                except Exception as e:
                    r = engine.PdfRenderResult(pdf=str(pdf), ok=False,
                                               message=f"{type(e).__name__}: {e}")
            results.append(r)
            self.one_done.emit(r)
        self.all_done.emit(results)


class ImagesToPdfWorker(QThread):
    """Gabungkan daftar gambar jadi satu PDF."""
    done = Signal(bool, str, int)  # ok, path atau pesan error, ukuran byte

    def __init__(self, images: Sequence[str], out_pdf: str, quality: int, parent=None):
        super().__init__(parent)
        self.images = list(images)
        self.out_pdf = out_pdf
        self.quality = quality

    def run(self) -> None:
        try:
            size = engine.images_to_pdf(self.images, self.out_pdf, self.quality)
            self.done.emit(True, self.out_pdf, size)
        except Exception as e:
            self.done.emit(False, f"{type(e).__name__}: {e}", 0)
