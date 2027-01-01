# comfyui-speech-bubble

이미지에 만화 말풍선을 그리는 ComfyUI 커스텀 노드입니다. 노드 이름은 **말풍선 추가 (Speech Bubble)** 이고 `image` 카테고리에 있습니다.

- 미리보기에서 말풍선을 드래그해 배치하고, 한 이미지에 여러 개를 추가할 수 있습니다.
- `placement`를 `auto`로 두면 정해 둔 위치 근처에서 인물과 다른 말풍선을 피해 자동으로 배치합니다.
- 모양은 `shout`(외침, 꼬리 없음)과 `round`(타원, 꼬리 있음), 글 방향은 가로와 세로를 지원합니다.

## 요구 사항

**Windows 전용**입니다. Windows에 설치된 글꼴만 찾습니다. ComfyUI 외에 추가로 설치할 패키지는 없습니다.

## 설치

`ComfyUI/custom_nodes` 폴더에서 실행한 뒤 ComfyUI를 다시 시작합니다.

```
git clone https://github.com/mgeekim/comfyui-speech-bubble.git
```

## 자동 배치

1. `placement`를 `auto`로 바꿉니다.
2. `person_mask`에 인물 마스크를 연결합니다(필수).
3. `face_mask`에 얼굴 마스크를 연결하면(선택) 몸을 가려야 할 때도 얼굴은 되도록 피하고, `round`의 꼬리가 얼굴을 향합니다.
4. 미리보기에서 말풍선을 대략 원하는 위치로 드래그합니다. `x`, `y`에 직접 입력해도 됩니다.

실행하면 각 말풍선을 정해 둔 위치에서 가장 가까운 빈자리에 놓습니다. 빈자리가 없으면 글꼴을 조금 줄이고, 그래도 없으면 가장 적게 가리는 곳에 놓습니다. 정해 둔 위치는 실행 후에도 `x`, `y`에 그대로 남습니다. `manual`로 바꾸면 자동 배치된 위치에서 이어서 조정할 수 있습니다.

### 노드 연결 예시

![이미지 불러오기 노드를 인물 영역과 얼굴 영역 노드에 연결하고, 두 노드의 MASK 출력을 말풍선 추가 노드의 person_mask와 face_mask에 각각 연결한 자동 배치 예시](docs/auto-placement.png)

연결 방법을 보여 주는 예시이며 실행 결과는 아닙니다. 노드 제목은 알아보기 쉽게 한글로 바꾼 것이므로, 노드를 추가할 때는 아래의 원래 이름으로 검색하세요.

| 예시의 제목 | 원래 노드 이름 |
|---|---|
| 이미지 불러오기 | `Load Image` |
| 인물 모델, 얼굴 모델 | `UltralyticsDetectorProvider` |
| 인물 영역 | `SEGM Detector (combined)` |
| 얼굴 영역 | `BBOX Detector (combined)` |
| 이미지 미리보기 | `Preview Image` |

마스크를 만드는 데 다음 노드 팩을 사용했습니다. 다른 방법으로 만든 마스크를 연결해도 됩니다.

- [ComfyUI-Impact-Pack](https://github.com/ltdrdata/ComfyUI-Impact-Pack): `SEGM Detector (combined)`, `BBOX Detector (combined)`
- [ComfyUI-Impact-Subpack](https://github.com/ltdrdata/ComfyUI-Impact-Subpack): `UltralyticsDetectorProvider`

검출 모델은 [Bingsu/adetailer](https://huggingface.co/Bingsu/adetailer/tree/main)에서 받아 `ComfyUI/models/ultralytics` 아래에 넣습니다. `person_yolov8m-seg.pt`는 `segm` 폴더, `face_yolov9c.pt`는 `bbox` 폴더입니다.

## 테스트

ComfyUI의 Python으로 노드 폴더에서 `python __init__.py`를 실행합니다. 마지막에 `ok`가 나오면 통과입니다.

## 라이선스

MIT
