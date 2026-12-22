import pytest
from unittest.mock import MagicMock, patch
from app.inference.face_adapter import FaceAdapter


def test_face_adapter_does_not_open_camera_on_init():
    adapter = FaceAdapter()
    assert adapter.is_running is False


@patch("cv2.VideoCapture")
def test_face_adapter_start_opens_capture_and_sets_running(mock_video_capture):
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    mock_video_capture.return_value = mock_cap

    adapter = FaceAdapter()
    adapter.start("session-123")

    assert adapter.is_running is True
    mock_video_capture.assert_called_once()


def test_face_adapter_handles_camera_unavailable():
    adapter = FaceAdapter()
    with patch("cv2.VideoCapture") as mock_video_capture:
        mock_cap = MagicMock()
        mock_cap.isOpened.return_value = False
        mock_video_capture.return_value = mock_cap

        with pytest.raises(Exception):
            adapter.start("session-123")
        assert adapter.is_running is False
