# 2D 촉수 물리

Pygame으로 만든 게임프로그래밍 프로젝트입니다. Verlet 적분으로 촉수를 움직이고, 마디 간격과 굽힘을 보정합니다. 목표점 유도와 원형 장애물 충돌을 추가하고 FABRIK 역운동학과 비교했습니다.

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

## 비교 모드

| 모드 | 기능 |
| --- | --- |
| A | Verlet 적분 + 마디 간격 유지 |
| B | A + 굽힘 제한 |
| C | B + 목표점 유도 |
| D | C + 마디와 원형 장애물 충돌 |
| I | FABRIK 역운동학 |

I 모드는 중력, 관성, 굽힘 제한, 충돌을 적용하지 않는 별도 비교입니다. D의 충돌은 마디만 검사하므로 마디 사이 선분은 장애물을 통과할 수 있고, 길이와 굽힘도 반복 보정 후 오차가 남을 수 있습니다.

## 측정

```bash
python benchmark.py
```

결과는 `output/final/benchmark_results.csv`에 저장됩니다. 촉수 수와 반복 횟수에 따른 물리 계산 시간, 마디 길이 오차, 굽힘 초과량, 목표점 거리, 장애물 침투를 측정합니다. 계산 시간에는 화면 그리기를 포함하지 않습니다.

## 참고

- [Soft-Body-Rope-and-Cloth-Simulator](https://github.com/ShreyasNanda/Soft-Body-Rope-and-Cloth-Simulator): Verlet 적분과 링크 길이 보정 방식 참고
- [pyfabrik](https://github.com/saleone/pyfabrik): FABRIK 반복 계산을 Pygame에 맞게 수정해 사용

외부 코드의 사용 범위는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), MIT 라이선스는 [LICENSES/pyfabrik_LICENSE.txt](LICENSES/pyfabrik_LICENSE.txt)에 정리했습니다.
