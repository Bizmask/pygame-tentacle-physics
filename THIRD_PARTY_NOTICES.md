# 사용한 외부 코드

## pyfabrik

- 원작자: Saša Savić
- 저장소: https://github.com/saleone/pyfabrik
- 사용 버전: `6649754f045f9e50af26e9d3675ec9dcfa41e7b2`
- 원본 함수: `pyfabrik/__init__.py`의 `FabrikBase._iterate`
- 적용 파일: `tentacle_demo.py`의 `solve_fabrik_positions`
- 라이선스: MIT. 원문은 `LICENSES/pyfabrik_LICENSE.txt`에 포함했다.

원본의 끝에서 뿌리 방향, 뿌리에서 끝 방향으로 마디 위치를 보정하는 두 반복을 Pygame의 Vector2에 맞춰 수정했다. 이 계산을 실행 코드 안의 함수로 넣어 사용한다.

프로젝트에 맞춰 최대 반복 횟수, 허용 오차, 실제 뿌리 좌표 기준의 도달 가능 거리, 벡터 길이가 0인 경우를 처리했다. 직선 배치에서 풀이가 정체되는 경우에는 작은 초기 굽힘을 넣는다. 순수 IK 모드를 몸체와 여러 촉수에 연결하고 이전 위치도 함께 갱신한다.

이 외부 IK 구현은 프로젝트에서 새로 만든 알고리즘이 아니다. 기존 Verlet 기반 A~D 모드와 비교하는 I 모드에 사용한다. I 모드에는 중력·관성·굽힘 제한·장애물 충돌을 적용하지 않는다.
