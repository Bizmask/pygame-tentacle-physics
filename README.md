# 2D 촉수 물리

Verlet 적분으로 촉수 마디를 움직이고, 마디 간격과 굽힘을 보정합니다. 촉수 끝은 마우스 주변의 목표점을 향합니다. 실행 코드와 간단한 측정은 `tentacle_demo.py` 한 파일에 넣었습니다.

## 실행

```bash
python tentacle_demo.py
```

## 조작

- 마우스: 촉수의 목표점
- 방향키: 몸체 이동 / Q, E: 회전
- Esc 또는 창 닫기: 종료

기본 설정은 촉수 10개, 마디 12개, 마디 간격 18픽셀, 반복 6회입니다. 목표점 유도는 물리 계산마다 한 번 적용하고 거리·굽힘 제약을 반복해서 보정합니다. 전체 길이보다 먼 목표에 도달하지 못할 수 있고, 보정 후에도 길이와 굽힘 오차가 남을 수 있습니다.



## 참고

- [Soft-Body-Rope-and-Cloth-Simulator](https://github.com/ShreyasNanda/Soft-Body-Rope-and-Cloth-Simulator): Verlet 적분과 링크 길이 보정 방식 참고
