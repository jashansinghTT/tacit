# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""LeRobot's video cameras, decoded with the OpenCV the package already installs (it reads AV1, LeRobot's codec).

v3.0 keeps many episodes in one file, `videos/{video_key}/chunk-XXX/file-YYY.mp4`, and `meta/episodes` gives each
episode's file and `from_timestamp`; v2.1 keeps one file per episode, `videos/chunk-XXX/{video_key}/episode_N.mp4`.
`Videos` reads frames in order, one open capture per file, and hands them out as JPEG.
"""
from __future__ import annotations

import json
from pathlib import Path

JPEG_QUALITY = 90


class VideoError(Exception):
    """A video file is missing, cannot be decoded here, or holds fewer frames than the data says."""


def _episode_rows(root: Path) -> dict[int, dict]:
    import pyarrow as pa
    import pyarrow.parquet as pq

    files = sorted((root / "meta" / "episodes").glob("*/*.parquet"))
    if not files:
        return {}
    return {int(r["episode_index"]): r for r in pa.concat_tables([pq.read_table(f) for f in files]).to_pylist()}


class Videos:
    """The video cameras of one LeRobot dataset."""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.info = json.loads((self.root / "meta" / "info.json").read_text())
        self.v3 = self.info.get("codebase_version") == "v3.0"
        self._episodes: dict[int, dict] | None = None
        self._caps: dict[Path, list] = {}          # path -> [capture, next frame index]

    def fps(self, key: str) -> float:
        f = self.info["features"].get(key) or {}
        return float((f.get("info") or f.get("video_info") or {}).get("video.fps") or self.info.get("fps") or 0) or 1.0

    def locate(self, key: str, episode: int) -> tuple[Path, int]:
        """The file holding `episode` of camera `key`, and the episode's first frame in it."""
        fmt = self.info.get("video_path") or ""
        if self.v3:
            if self._episodes is None:
                self._episodes = _episode_rows(self.root)
            row = self._episodes.get(episode) or {}
            c, f = row.get(f"videos/{key}/chunk_index"), row.get(f"videos/{key}/file_index")
            if c is None or f is None:
                raise VideoError(f"meta/episodes does not say which video file holds episode {episode} of {key}")
            path = self.root / fmt.format(video_key=key, chunk_index=c, file_index=f)
            return path, round(float(row.get(f"videos/{key}/from_timestamp") or 0.0) * self.fps(key))
        chunk = episode // int(self.info.get("chunks_size") or 1000)
        return self.root / fmt.format(video_key=key, episode_chunk=chunk, episode_index=episode), 0

    def frames(self, key: str, episode: int, n: int) -> list[bytes]:
        """`n` frames of `episode` of camera `key`, as JPEG."""
        import cv2

        path, start = self.locate(key, episode)
        if not path.is_file():
            raise VideoError(f"{path.relative_to(self.root)} is missing")
        cap = self._caps.get(path)
        if cap is None or cap[1] > start:                 # first use, or the episodes come out of order
            if cap is not None:
                cap[0].release()
            capture = cv2.VideoCapture(str(path))
            if not capture.isOpened():
                raise VideoError(f"{path.relative_to(self.root)} cannot be decoded here")
            cap = self._caps[path] = [capture, 0]
        while cap[1] < start:
            if not cap[0].grab():
                raise VideoError(f"{path.relative_to(self.root)} ends before episode {episode} starts")
            cap[1] += 1
        out = []
        for _ in range(n):
            ok, frame = cap[0].read()
            if not ok:
                raise VideoError(f"{path.relative_to(self.root)} has fewer frames than episode {episode} of {key}")
            cap[1] += 1
            ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
            out.append(buf.tobytes())
        return out

    def first_frame(self, key: str) -> bytes:
        return self.frames(key, 0, 1)[0]

    def close(self) -> None:
        for cap, _ in self._caps.values():
            cap.release()
        self._caps.clear()
