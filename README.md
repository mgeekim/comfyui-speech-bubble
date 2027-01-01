# comfyui-speech-bubble

이미지에 만화 말풍선을 그리는 ComfyUI 커스텀 노드입니다. 노드 이름은 **말풍선 추가 (Speech Bubble)** 이고 `image` 카테고리에 있습니다.

- 미리보기에서 말풍선을 드래그해 배치하고, 한 이미지에 여러 개를 추가할 수 있습니다.
- `placement`를 `auto`로 두면 인물과 다른 말풍선을 피해 자동으로 배치합니다.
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

빈자리가 없으면 글꼴을 조금 줄이고, 그래도 없으면 가장 적게 가리는 곳에 놓습니다. 위치는 `seed`에 따라 달라집니다.

## 테스트

ComfyUI의 Python으로 노드 폴더에서 `python __init__.py`를 실행합니다. 마지막에 `ok`가 나오면 통과입니다.

## 라이선스

MIT
