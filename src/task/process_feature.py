import glob
import os

import cv2
import numpy as np

from src.task.BaseWWTask import convert_bw, binarize_for_matching, convert_dialog_icon, isolate_gua_strokes

_ABYSS_TOWER_MARKER_BIN = None
_ABYSS_TOWER_MARKER_LOADED = False


def _load_abyss_tower_marker_binary():
    global _ABYSS_TOWER_MARKER_BIN, _ABYSS_TOWER_MARKER_LOADED
    if not _ABYSS_TOWER_MARKER_LOADED:
        _ABYSS_TOWER_MARKER_LOADED = True
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        tpl_dir = os.path.join(repo_root, 'assets', 'templates')
        matches = sorted(glob.glob(os.path.join(tpl_dir, 'abyss_tower_start_marker_*.png')))
        if matches:
            data = np.fromfile(matches[0], dtype=np.uint8)
            raw = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
            if raw is not None:
                _ABYSS_TOWER_MARKER_BIN = binarize_for_matching(raw)
    return _ABYSS_TOWER_MARKER_BIN


def _binarize_abyss_tower_marker(mat):
    # Binarize at native 4K before downscaling so thin anti-aliased white strokes
    # are not eroded below threshold 244 at 1080p/1440p/720p.
    raw_bin = _load_abyss_tower_marker_binary()
    if raw_bin is None:
        return binarize_for_matching(mat)
    target_h, target_w = mat.shape[:2]
    if raw_bin.shape[0] != target_h or raw_bin.shape[1] != target_w:
        interp = cv2.INTER_AREA if target_h < raw_bin.shape[0] else cv2.INTER_LINEAR
        return cv2.resize(raw_bin, (target_w, target_h), interpolation=interp)
    return raw_bin.copy()


def process_feature(feature_name, feature):
    if feature_name == 'illusive_realm_exit':
        feature.mat = convert_bw(feature.mat)
    elif feature_name == 'abyss_tower_start_marker':
        feature.mat = _binarize_abyss_tower_marker(feature.mat)
    elif feature_name == 'purple_target_distance_icon':
        feature.mat = binarize_for_matching(feature.mat)
    elif feature_name == 'world_earth_icon':
        feature.mat = convert_bw(feature.mat)
    elif feature_name == 'skip_dialog_new':
        feature.mat = convert_dialog_icon(feature.mat)
    elif feature_name == 'mouse_forte':
        feature.mat = binarize_for_matching(feature.mat)
    elif feature_name == 'e_forte':
        feature.mat = binarize_for_matching(feature.mat, 220)
    elif feature_name in ('douling_gen', 'douling_zhen'):
        feature.mat = isolate_gua_strokes(feature.mat)
