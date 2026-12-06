# Ex Anima 개발 현황

2026-12-06 기준. 최신 공개 릴리스는 v0.1.2 Windows x64다. 패키지에는 독립 추론 CLI, 2D 전투 Sandbox, 안정형·공격형 예제 모델과 Neural Visualizer가 들어 있다. [v0.1.2 릴리스](https://github.com/ex-anima/docs/releases/tag/v0.1.2) · [Windows x64 ZIP](https://github.com/ex-anima/docs/releases/download/v0.1.2/ExAnima-v0.1.2-windows-x64.zip) · [SHA-256](https://github.com/ex-anima/docs/releases/download/v0.1.2/ExAnima-v0.1.2-windows-x64.zip.sha256)

## 릴리스 이력

| 버전 | 공개일 (KST) | 주요 변경 |
| --- | --- | --- |
| [v0.1.0](https://github.com/ex-anima/docs/releases/tag/v0.1.0) | 2026-11-28 | Core 오프라인 학습·독립 추론, Sandbox 시연 기록·재생과 성향별 모델을 Windows x64 패키지로 처음 공개했다. |
| [v0.1.1](https://github.com/ex-anima/docs/releases/tag/v0.1.1) | 2026-11-29 | 공격형 예제에 시연 4판으로 학습한 시드 7 모델을 채택했다. 새 기본 배치 48판에서 v0.1.0 공격형 대비 승리 43→48판, 총 피격량 1,628→240을 기록했다. |
| [v0.1.2](https://github.com/ex-anima/docs/releases/tag/v0.1.2) | 2026-11-29 | 신경망 연결·활성 및 출력 기여도, 에폭별 손실을 조회하는 Visualizer와 `start-visualizer.cmd`를 추가했다. 두 예제 모델의 메타데이터와 가중치는 v0.1.1과 일치한다. |

## 구현 및 검증

| 구성 요소 | 공개 구현과 검증 근거 |
| --- | --- |
| Core | C++17 정적 라이브러리. 현재 관측, 단일 은닉층 ReLU MLP, 단일 선택 Behavioral Cloning 및 SGD를 지원한다. Windows x64에서 v0.1.2 공개 소스로 학습 포함·추론 전용 Release 빌드를 새로 구성해 Core CTest 1/1을 통과했다. 두 모델을 재학습해 메타데이터·가중치·손실 파일이 배포본과 바이트 단위로 일치했고, 모델별 관측 64개에서 두 빌드와 배포 CLI의 추론 결과가 일치했다. [공개 소스](https://github.com/ex-anima/core/tree/93f136b4f05d4cc8cd9f5c0b8899a27883c36c0f) · [C++ API·빌드·파일 규격](CORE_OFFLINE_BC.md) |
| Combat Sandbox | Win32/GDI 조작과 60 Hz 고정 틱, 시드별 시연·재생, 표준 입출력 외부 정책 실행을 지원한다. v0.1.2 배포 조합을 기본 배치 48개 시드로 실행해 총 96개 재생이 v0.1.1 검증 기록과 일치했다. [공개 소스](https://github.com/ex-anima/combat-sandbox/tree/a99c5075377e232c8c71be907ab8bdacc08fe2b9) · [TSV 규격](SANDBOX_EPISODE_LOG.md) · [외부 정책과 판단 데이터](SANDBOX_DECISIONS.md) |
| Experiment Suite | Python 도구로 시연을 10 Hz 단일 판단으로 변환하고 참조 정책과 Core 모델을 비교한다. 배포 예제 실행기는 모델 해시와 입출력 계약을 확인한 뒤 동일한 평가 시드로 두 모델을 실행하고 재생을 검증한다. [공개 소스](https://github.com/ex-anima/experiment-suite/tree/d580a960e23244b2c76975f60998d2aff7ef4ab1) · [Notion 기준선 실험](https://app.notion.com/p/4252b85101c8815a8ffaeb0d144cd0e0) |
| Neural Visualizer | 두 모델에 같은 관측을 입력하고 Core CLI의 선택과 점수를 비교한다. 브라우저에서 그래프, 연결 상세, 에폭 선택과 관측 변경 후 갱신을 확인했다. 선택 옵션 `--loss-history`로 계산한 안정형 78개와 공격형 460개 손실 값이 패키지에 들어 있다. [공개 소스](https://github.com/ex-anima/neural-visualizer/tree/556688de5fd75b7950aeb9174b54be9ff9d79e29) · [손실 기록 형식](CORE_OFFLINE_BC.md#에폭별-학습-손실) · [Notion 시각화 검증](https://app.notion.com/p/4252b85101c8817dab7df9b486a3145f) |

## 전투 기준선과 재현 조건

v0.1.1·v0.1.2 모델은 현재 관측 특성 18개로 6틱마다 결정을 내린다. 안정형은 화면 기준 이동을, 공격형은 상대 기준 이동을 사용한다. 두 모델 모두 학습 난수 시드 7, 은닉 유닛 32개, 학습률 0.03과 클래스 가중치를 사용했다. 안정형은 24판에서 추출한 1,709개 판단을 77에폭, 공격형은 4판에서 추출한 326개 판단을 459에폭 학습했다.

| 기본 배치 출시 지표 | 합격선 | v0.1.1·v0.1.2 배포 조합 |
| --- | ---: | ---: |
| 동일 시드에서 두 성향 재현 | 44/48쌍 이상 | 48/48쌍 |
| 안정형의 공격 예고 중 사거리 내 체류 | 75% 이하 | 1,403/2,495틱 (56.23%) |
| 안정형의 반복 코너 피격 | 2/48판 이하 | 0/48판 |

학습 에피소드 시드와 평가 시드 48개는 서로 겹치지 않는다. v0.1.2 ZIP의 `models/candidate.json`에 모델 해시, 48개 시드, 6틱 판단 간격과 3,600틱 한도가 들어 있다. `manifest.json`에는 소스 리비전과 포함 파일 해시가 있다. 예제 실행은 Windows x64, Python 3.10 이상과 Microsoft Visual C++ x64 런타임에서 확인했다. ZIP을 풀고 다음 명령을 실행한다. 전체 48쌍을 재현하려면 `--seed 1741797911`을 생략하고 새 출력 디렉터리를 사용한다. 학습 원본과 원시 실험 기록은 작업공간에 보관한다. [출시 기준](PROJECT_PLAN.md#v010-출시-기준) · [검증 및 설계 기록](https://app.notion.com/p/4252b85101c88069b816cea6429a0b8f)

```powershell
python -B .\source\experiment-suite\core_candidate.py .\models .\bin\exanima-infer.exe .\bin\exanima-sandbox.exe .\demo-output --seed 1741797911
```

## 2026-12-04 맵·회복 후속 검증

- 같은 시드 48개에서 벽 위치와 상대 회복 길이를 교차해 384판을 검증했다. 배포 기본 맵 96판의 기록을 먼저 재현했고, 새 조건의 실패·누락은 0건이었다. 벽 근처에서 공격형의 승리는 회복을 줄였을 때 46/48→19/48로 바뀌었다.
- 공격형의 벽 근처 회복 활용률은 전체 구간 기준 198/212(93.4%)→178/241(73.9%)였다. 짧은 회복 미사용 63구간 중 45개에는 공격 가능한 판단 틱이 있었다.
- 두 벽 조건의 공격형 96판을 재사용해 42,662틱의 입력과 7,177개 판단을 대조했다. 대상 45구간의 공격 가능 판단 126개에서 모델의 능력 선택은 모두 `none`이었다. 실행기 차단은 0건이었다. 첫 공격 가능 틱까지 `retreat+none`이 이어졌다는 가설은 기각했다.

[검증 방법과 결과 데이터](experiments/v0.1.2-recovery-analysis/README.md) · [Notion 실험 기록](https://app.notion.com/p/4252b85101c8815a8ffaeb0d144cd0e0)

## 2026-12-04 공격형 fixed-X 시드 7 후보 검증

별도 후보 검증에서 v0.1.2 배포 공격형과 두 절대 X 입력을 0.5로 고정한 학습 시드 7 후보를 새 전투 시드 48개로 비교했다. `wall-short` 전체 회복 근접 적용률은 169/240(70.42%)에서 180/224(80.36%)로 올랐다. 첫 회복 근접 적용은 39/48에서 47/48로 늘었다. 기본 배치와 `inset`은 각각 성향 48/48쌍과 48승을 유지했다. 후보 검증의 결론은 **채택 권고**다. 현재 정식 배포본은 v0.1.2다. [Notion 검증 요약](https://app.notion.com/p/4252b85101c88069b816cea6429a0b8f)

## 2026-12-06 추격 방향 변화에서 두 모델의 성향 검증

v0.1.2에 배포된 안정형·공격형 모델을 사용해 상대 추격 방향 세 조건을 동일한 48개 시드에서 **288판** 비교했다. 성향 복합 기준은 직접 추격 **48/48쌍**, 8방향 **48/48쌍**, 4방향 **40/48쌍**이 통과했다. 실행 실패·누락·분석 검증 실패는 각각 0건이다. 안정형은 세 조건에서 각각 48승을 기록했다. 4방향에서 공격형은 40승·5패·틱 한도 3판이었고 승리를 놓친 8판에서는 공격이 한 번도 적용되지 않았다. [실험 요약과 재현 절차](experiments/v0.1.2-opponent-pursuit/README.md)

## 2026-12-06 Windows Sandbox 기록 관전

Windows Sandbox 작업 브랜치에 `--watch`와 `Ctrl+O`를 추가했다. 완결된 에피소드 TSV를 열어 `Space`로 재생·일시정지하고, `→`로 한 틱씩 이동하며, `Home`으로 첫 틱에 돌아간다. 저장된 상태를 표시하며 추론이나 전투 재시뮬레이션을 수행하지 않는다. Windows x64 Release 빌드와 CTest 3/3을 통과했다. 안정형 대표 기록의 시드 `3875114228`에서 0·148·308틱 화면을 확인했다. [관전 구현](https://github.com/ex-anima/combat-sandbox/commit/412417fee5f04dd462d33cbac5c914abf087af0b) · [지원 형식과 조작](SANDBOX_EPISODE_LOG.md#windows에서-기록-관전)

## Windows x64 자원 기준선

Ryzen 7 7800X3D, Windows 빌드 26300과 v0.1.1 바이너리의 측정값이다. 학습은 성향별 세 번 실행했고, Core CLI 추론은 모델별 18,432건을 측정했다. 왕복 지연에는 Python의 JSONL 파이프 입출력과 응답 파싱이 포함된다.

| 지표 | 안정형 | 공격형 |
| --- | ---: | ---: |
| 학습 경과 시간 중앙값 | 293.2 ms | 168.7 ms |
| 학습 최대 작업 집합 | 5.46 MiB | 5.48 MiB |
| Core CLI 추론 p50 / p95 | 32.4 / 78.1 µs | 25.6 / 66.8 µs |
| Windows 창 그리기 호출 간격 p95 | 16.45 ms | 16.57 ms |

기본 배치 1대1 무렌더링 상태 수신 간격은 총 39,263틱에서 16.67 ms를 넘지 않았다. 단일 Core CLI에 1·8·32개 개체에 해당하는 요청을 100 ms마다 넣었을 때 모델별 초당 10·80·320건을 완료했다. 총 576개 판단 주기에서 100 ms 초과는 없었다. 실제 다중 개체 Sandbox의 상태 갱신과 렌더링 비용은 별도 검증 항목이다. [측정 조건과 검증 기록](https://app.notion.com/p/4252b85101c8815a8ffaeb0d144cd0e0)

## 채택 결정과 후속 범위

- 안정형의 화면 기준 8방향 **행동 라벨**은 상대 기준 라벨과 비교해 학습 시드 4/5개에서 종합 개선 조건을 충족했다. 전진 가능 비율과 이동 손실률을 입력에 추가한 **관측 특성** 실험은 채택 기준에 미달했다.
- 공격형은 추가 시연의 4번째·6번째를 포함한 조합이 독립 평가에서 학습 시드 3/5개로 종합 개선 조건을 충족했다. 별도 출시 시드 평가를 통과한 모델은 학습 시드 7이다.
- 직전 0.1·0.2초를 쌓은 관측 이력은 종합 개선 조건을 충족한 학습 시드가 0/5개였다. 배포 모델은 현재 관측을 유지한다. Adam, 1·3·5·10·20·30·60분 시연 분량 비교와 타 플랫폼 검증은 후속 검토 범위다. 변경 배치 `inset`은 전이 평가에 사용한다.
- [실험 결과와 판단 근거](https://app.notion.com/p/4252b85101c8815a8ffaeb0d144cd0e0) · [프로젝트 홈](https://app.notion.com/p/4252b85101c88069b816cea6429a0b8f)

## 후속 작업

아래 항목을 Ex Anima Development의 `Backlog`에 기록한다. 착수 순서와 일정은 각 작업에서 정한다.

- **시연 시간별 성향 재현 검증** · 안정형·공격형의 1·3·5·10·20·30·60분 시연량을 비교해 원하는 성향을 재현하는 데 필요한 시연량을 확인한다.
- **다중 개체 성능과 타 플랫폼 검증** · 여러 개체가 한 장면에서 움직이는 상황에서 추론·상태 갱신·렌더링 비용을 측정한다. Windows x64 외 검증 범위는 착수 시 정한다.
- **Adam과 SGD 비교 검증** · 동일한 데이터와 모델 구조에서 Adam과 현재 SGD를 비교한다. 채택 여부는 결과를 검토한 뒤 결정한다.

[GitHub Projects](https://github.com/orgs/ex-anima/projects/1/views/1) · [Notion 작업 보드](https://app.notion.com/p/4252b85101c881fcb6e6c33f7da33ffa)
