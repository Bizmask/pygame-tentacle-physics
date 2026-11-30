# 2D 촉수 물리

Verlet 적분으로 촉수 마디를 움직이고, 마디 간격과 굽힘을 보정합니다. 촉수 끝은 마우스 주변의 목표점을 향합니다. 실행 코드와 간단한 측정은 `tentacle_demo.py` 한 파일에 넣었습니다.

## 실행

```bash
pip install -r requirements.txt
python tentacle_demo.py
```

## 조작

- 마우스: 촉수의 목표점
- 방향키: 몸체 이동 / Q, E: 회전
- 1, 2, 3: 촉수 1개, 10개, 30개
- +, -: 제약 반복 횟수 / Space: 마디 표시
- R: 초기화 / Esc: 종료

기본 설정은 촉수 10개, 마디 12개, 마디 간격 18픽셀, 반복 6회입니다. 목표점 유도는 물리 계산마다 한 번 적용하고 거리·굽힘 제약을 반복해서 보정합니다. 전체 길이보다 먼 목표에 도달하지 못할 수 있고, 보정 후에도 길이와 굽힘 오차가 남을 수 있습니다.

## 간단한 측정

```bash
python tentacle_demo.py --measure
```

촉수 수 1·10·30개를 반복 6회에서 비교하고, 촉수 10개에서는 반복 1·3·6·10회를 비교합니다. 중복 조건을 제외한 총 6가지를 한 번씩 측정합니다. 같은 목표 경로에서 60회 준비 후 240회의 평균 물리 계산 시간, 마디 길이 오차, 목표점 거리를 `benchmark_results.csv`에 저장합니다. 시간 간격은 1/60초이며 화면 그리기는 계산 시간에서 제외합니다.

## 참고

- [Soft-Body-Rope-and-Cloth-Simulator](https://github.com/ShreyasNanda/Soft-Body-Rope-and-Cloth-Simulator): Verlet 적분과 링크 길이 보정 방식 참고
