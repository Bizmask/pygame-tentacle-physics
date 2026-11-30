# 2D 촉수 물리

Pygame으로 만든 촉수 물리 데모입니다. 실행 코드와 간단한 측정을 `tentacle_demo.py` 한 파일에 넣었습니다.

## 실행

```bash
pip install -r requirements.txt
python tentacle_demo.py
```

## 조작

- 마우스: 촉수의 목표점
- 방향키: 몸체 이동 / Q, E: 회전
- A, B, C, D, I: 모드 변경
- 1, 2, 3: 촉수 1개, 10개, 30개
- +, -: 반복 횟수 / Space: 마디 표시
- R: 초기화 / Esc: 종료

| 모드 | 기능 |
| --- | --- |
| A | Verlet 적분 + 마디 간격 유지 |
| B | A + 굽힘 제한 |
| C | B + 목표점 유도 |
| D | C + 마디와 원형 장애물 충돌 |
| I | FABRIK 역운동학 |

I는 중력, 관성, 굽힘 제한, 충돌을 적용하지 않는 별도 비교 모드입니다. D의 충돌은 마디만 검사하므로 마디 사이 선분은 장애물을 통과할 수 있습니다. 길이와 굽힘도 보정 후 오차가 남을 수 있습니다.

## 간단한 측정

```bash
python tentacle_demo.py --measure
```

A·B·C·D·I 모드의 촉수 10개와 D 모드의 1개·30개, 총 7가지를 한 번씩 측정합니다. 반복 횟수는 6회, 시간 간격은 1/60초로 고정합니다. 같은 목표 경로에서 60회 준비 후 240회의 평균 물리 계산 시간, 마디 길이 오차, 목표점 거리를 `benchmark_results.csv`에 저장합니다. 화면 그리기는 계산 시간에서 제외합니다. 모드마다 적용한 기능이 다르므로 계산 시간만으로 우열을 판단하지 않습니다.

## 참고

- [Soft-Body-Rope-and-Cloth-Simulator](https://github.com/ShreyasNanda/Soft-Body-Rope-and-Cloth-Simulator): Verlet 적분과 링크 길이 보정 방식 참고
- [pyfabrik](https://github.com/saleone/pyfabrik): FABRIK 반복 계산을 Pygame에 맞게 수정해 사용

외부 코드의 사용 범위는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), MIT 라이선스는 [LICENSES/pyfabrik_LICENSE.txt](LICENSES/pyfabrik_LICENSE.txt)에 정리했습니다.
