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

## 말풍선 자동 배치 방법

1. `placement`를 `auto`로 바꿉니다.
2. `person_mask`에 인물 마스크를 연결합니다(필수).
3. `face_mask`에 얼굴 마스크를 연결하면(선택) 몸을 가려야 할 때도 얼굴은 되도록 피하고, `round`의 꼬리가 얼굴을 향합니다.
4. 미리보기에서 말풍선을 대략 원하는 위치로 드래그합니다. `x`, `y`에 직접 입력해도 됩니다.

실행하면 각 말풍선을 정해 둔 위치에서 가장 가까운 빈자리에 놓습니다. 빈자리가 없으면 글꼴을 조금 줄이고, 그래도 없으면 가장 적게 가리는 곳에 놓습니다. 정해 둔 위치는 실행 후에도 `x`, `y`에 그대로 남습니다. `manual`로 바꾸면 자동 배치된 위치에서 이어서 조정할 수 있습니다.

### 노드 연결 예시

![이미지 불러오기 노드를 인물 영역과 얼굴 영역 노드에 연결하고, 두 노드의 MASK 출력을 말풍선 추가 노드의 person_mask와 face_mask에 각각 연결한 자동 배치 예시](docs/auto-placement.png)

연결 방법을 보여 주는 예시이며 실행 결과는 아닙니다. 노드 제목은 알아보기 쉽게 한글로 바꾼 것이므로, 노드를 추가할 때는 아래의 원래 이름으로 검색하세요.

| 예시의 제목 | 원래 노드 이름 | 예시 모델 | 모델 저장 폴더 |
|---|---|---|---|
| 이미지 불러오기 | `Load Image` | - | - |
| 인물 모델 | `UltralyticsDetectorProvider` | [`person_yolov8m-seg.pt`](https://huggingface.co/Bingsu/adetailer/blob/main/person_yolov8m-seg.pt) | `ComfyUI/models/ultralytics/segm` |
| 얼굴 모델 | `UltralyticsDetectorProvider` | [`face_yolov9c.pt`](https://huggingface.co/Bingsu/adetailer/blob/main/face_yolov9c.pt) | `ComfyUI/models/ultralytics/bbox` |
| 인물 영역 | `SEGM Detector (combined)` | - | - |
| 얼굴 영역 | `BBOX Detector (combined)` | - | - |
| 이미지 미리보기 | `Preview Image` | - | - |

마스크를 만드는 데 다음 노드 팩을 사용했습니다. 다른 방법으로 만든 마스크를 연결해도 됩니다.

- [ComfyUI-Impact-Pack](https://github.com/ltdrdata/ComfyUI-Impact-Pack): `SEGM Detector (combined)`, `BBOX Detector (combined)`
- [ComfyUI-Impact-Subpack](https://github.com/ltdrdata/ComfyUI-Impact-Subpack): `UltralyticsDetectorProvider`

검출 모델은 [Bingsu/adetailer](https://huggingface.co/Bingsu/adetailer/tree/main)에서 받아 표의 폴더에 넣습니다.

## AI 에이전트용 연결 정보

AI 에이전트나 스크립트가 이 노드를 워크플로에 추가하고 연결할 때 필요한 정보입니다. 아래 그래프는 모두 ComfyUI API 형식입니다.

### 설치 확인

`GET /object_info/SpeechBubble`의 응답에 `SpeechBubble` 키가 있으면 사용할 수 있습니다. 없으면 [설치](#설치) 후 ComfyUI를 다시 시작합니다. 기본 서버 주소는 `http://127.0.0.1:8188`입니다.

### 입력과 출력

- `class_type`: `SpeechBubble`
- 화면 표시 이름: `말풍선 추가 (Speech Bubble)`
- 출력: 슬롯 0, `IMAGE`

| 입력 | 타입 | 필수 | UI 기본값 | 범위 또는 선택지 | 설명 |
|---|---|---|---|---|---|
| `images` | IMAGE | 예 | 없음 | 연결 | 말풍선을 그릴 이미지. 배치의 모든 이미지에 같은 말풍선을 그림 |
| `text` | STRING | 예 | `안녕하세요!` | | 대사. `\n`으로 줄바꿈. 비어 있으면 그리지 않음 |
| `x`, `y` | FLOAT | 예 | `0.5`, `0.2` | 0~1 | 말풍선 중심 |
| `tail_x`, `tail_y` | FLOAT | 예 | `0.5`, `0.45` | 0~1 | 꼬리 끝. `round`에서만 사용 |
| `font_size` | INT | 예 | `40` | 8~512 | 픽셀. 말풍선이 이미지보다 크면 자동으로 줄어듦 |
| `max_text_width` | FLOAT | 예 | `0.4` | 0.05~1 | 줄바꿈 기준. 이미지 너비(세로쓰기는 높이)에 대한 비율 |
| `shape` | 선택 | 예 | `shout` | `shout`, `round` | `shout`는 꼬리 없음, `round`는 꼬리 있음 |
| `seed` | INT | 예 | `0` | 0~4294967295 | `shout` 윤곽에만 영향. 위치에는 영향 없음 |
| `font` | 선택 | 예 | `Malgun Gothic Bold` | 설치된 글꼴 | 아래 참고 |
| `padding` | FLOAT | 예 | `0.5` | 0~5 | 글자 주변 여백. 글꼴 크기의 배수 |
| `direction` | 선택 | 예 | `horizontal` | `horizontal`, `vertical` | `vertical`은 오른쪽 열부터 세로쓰기 |
| `bubbles` | STRING | 아니요 | `""` | JSON 문자열 | 말풍선이 여러 개일 때 사용 |
| `placement` | 선택 | 아니요 | `manual` | `manual`, `auto` | 배치 방식 |
| `person_mask` | MASK | `auto`일 때 | 없음 | 연결 | 피할 인물 영역 |
| `face_mask` | MASK | 아니요 | 없음 | 연결 | 더 강하게 피할 얼굴 영역. `auto`에서만 사용 |

- API 형식에서는 기본값이 자동으로 채워지지 않습니다. 필수 입력을 모두 넣으세요.
- `placement`가 `auto`인데 `person_mask`가 없으면 `Auto placement needs a person_mask` 오류가 납니다.
- `font` 선택지는 PC마다 다릅니다. `/object_info/SpeechBubble` 응답의 `SpeechBubble.input.required.font[0]`에 있는 이름만 사용하세요.

### 위치 지정

좌표는 이미지 크기에 대한 비율이며 왼쪽 위가 `(0, 0)`, 오른쪽 아래가 `(1, 1)`입니다.

- `manual`: `x`, `y`에 그대로 놓습니다. 이미지 밖으로 나가면 안쪽으로 옮깁니다. 꼬리 끝을 말풍선 안에 두면 꼬리가 보이지 않습니다.
- `auto`: `x`, `y`는 원하는 대략적인 위치이고, 실제로는 가장 가까운 빈자리에 놓습니다. `tail_x`, `tail_y`는 무시하고 꼬리가 가장 가까운 얼굴(없으면 인물)을 향합니다.
- `auto`의 실제 배치 결과는 실행 후 `GET /history/{prompt_id}`의 `outputs`에서 이 노드의 `bubble_placed`로 확인할 수 있습니다.

### 자동 배치 그래프

위 스크린샷과 같은 연결입니다. `example.png`는 `ComfyUI/input`에 있는 파일 이름으로 바꾸세요.

```json
{
  "1": {"class_type": "LoadImage", "inputs": {"image": "example.png"}},
  "2": {"class_type": "UltralyticsDetectorProvider", "inputs": {"model_name": "segm/person_yolov8m-seg.pt"}},
  "3": {"class_type": "UltralyticsDetectorProvider", "inputs": {"model_name": "bbox/face_yolov9c.pt"}},
  "4": {"class_type": "SegmDetectorCombined_v2", "inputs": {"segm_detector": ["2", 1], "image": ["1", 0], "threshold": 0.5, "dilation": 0}},
  "5": {"class_type": "BboxDetectorCombined_v2", "inputs": {"bbox_detector": ["3", 0], "image": ["1", 0], "threshold": 0.5, "dilation": 4}},
  "6": {
    "class_type": "SpeechBubble",
    "inputs": {
      "images": ["1", 0],
      "person_mask": ["4", 0],
      "face_mask": ["5", 0],
      "text": "안녕하세요!",
      "x": 0.25,
      "y": 0.2,
      "tail_x": 0.5,
      "tail_y": 0.45,
      "font_size": 40,
      "max_text_width": 0.4,
      "shape": "shout",
      "seed": 0,
      "font": "Malgun Gothic Bold",
      "padding": 0.5,
      "direction": "horizontal",
      "placement": "auto"
    }
  },
  "7": {"class_type": "PreviewImage", "inputs": {"images": ["6", 0]}}
}
```

링크는 `["노드 ID", 출력 슬롯]`입니다. `UltralyticsDetectorProvider`는 슬롯 0이 `BBOX_DETECTOR`, 슬롯 1이 `SEGM_DETECTOR`이므로 바꿔 연결하지 않도록 주의하세요.

| 출력 | 입력 | 타입 |
|---|---|---|
| `LoadImage` 슬롯 0 | `SegmDetectorCombined_v2.image`, `BboxDetectorCombined_v2.image`, `SpeechBubble.images` | IMAGE |
| 인물 `UltralyticsDetectorProvider` 슬롯 1 | `SegmDetectorCombined_v2.segm_detector` | SEGM_DETECTOR |
| 얼굴 `UltralyticsDetectorProvider` 슬롯 0 | `BboxDetectorCombined_v2.bbox_detector` | BBOX_DETECTOR |
| `SegmDetectorCombined_v2` 슬롯 0 | `SpeechBubble.person_mask` | MASK |
| `BboxDetectorCombined_v2` 슬롯 0 | `SpeechBubble.face_mask` | MASK |
| `SpeechBubble` 슬롯 0 | `PreviewImage.images` 또는 `SaveImage.images` | IMAGE |

실행하려면 그래프를 `{"prompt": <그래프>}`로 감싸 `POST /prompt`로 보냅니다.

### 기존 그래프에 추가하기

1. 저장 노드(`SaveImage` 또는 `PreviewImage`)의 `images`에 들어 있는 링크를 찾습니다. 예: `["8", 0]`
2. 기존 그래프와 겹치지 않는 ID로 위 예시의 `2`~`6`번 노드를 추가하고, 노드 사이의 링크도 새 ID로 바꿉니다.
3. 예시의 `["1", 0]` 세 곳(`4`, `5`, `6`번 노드)을 1에서 찾은 링크로 바꿉니다.
4. 저장 노드의 `images`를 `["SpeechBubble 노드 ID", 0]`으로 바꿉니다.

위치를 직접 정하려면 `SpeechBubble` 노드만 추가하고 `placement`를 `manual`로 둔 뒤 `person_mask`와 `face_mask`를 뺍니다. 이때는 검출 노드 팩이 필요 없습니다.

### 말풍선 여러 개

말풍선 하나는 노드의 입력값으로, 나머지는 `bubbles`의 `others`로 전달합니다. `bubbles`는 객체가 아니라 **JSON 문자열**입니다.

```json
{
  "bubbles": "{\"selected\": 0, \"others\": [{\"text\": \"반갑습니다!\", \"x\": 0.75, \"y\": 0.7, \"tail_x\": 0.5, \"tail_y\": 0.5, \"font_size\": 40, \"max_text_width\": 0.4, \"shape\": \"round\", \"font\": \"Malgun Gothic Bold\", \"padding\": 0.5, \"direction\": \"horizontal\"}]}"
}
```

- `others`의 각 항목에는 예시의 키 11개가 모두 필요합니다. `seed`, `placement`, 마스크는 노드 전체에 공통이므로 넣지 않습니다.
- `selected`는 노드 입력값의 말풍선이 전체 목록에서 차지하는 순서(0부터)입니다. 뒤에 있는 말풍선이 위에 그려지고, `auto`에서는 앞에 있는 말풍선부터 자리를 잡습니다.

### UI 형식 워크플로 파일

UI에서 저장한 파일은 링크와 슬롯을 따로 관리하므로 API 형식을 쓰는 편이 간단합니다. 직접 수정해야 한다면 `SpeechBubble`의 `widgets_values` 순서는 다음과 같습니다. `seed` 다음에 API 형식에는 없는 `control_after_generate` 값(`fixed`, `randomize` 등)이 하나 더 있습니다.

`text`, `x`, `y`, `tail_x`, `tail_y`, `font_size`, `max_text_width`, `shape`, `seed`, `control_after_generate`, `font`, `padding`, `direction`, `bubbles`, `placement`

## 테스트

ComfyUI의 Python으로 노드 폴더에서 `python __init__.py`를 실행합니다. 마지막에 `ok`가 나오면 통과입니다.

## 라이선스

MIT
