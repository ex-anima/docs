# Ex Anima v0.1.2 맵 비교와 추론 자원

2026-12-03 · Windows x64

`cautious`와 `aggressive`는 기본 맵과 `inset`의 동일한 48개 시드에서 성향 차이를 유지했다. `cautious`는 두 맵 모두 더 멀리서 공격했지만 `inset`에서 후퇴가 줄었다. `aggressive`는 두 맵에서 같은 37개 시드에 `cautious`보다 먼저 접근했고, 두 맵의 모든 판에서 상대의 회복 중 근접 공격을 했다. 이 실험의 v0.1.2 Core CLI를 사용해 두 모델의 추론 시간과 메모리도 측정했다. [v0.1.2 릴리스](https://github.com/ex-anima/docs/releases/tag/v0.1.2)

## 대표 리플레이

![안정형 모델 시드 2451002100의 기본 맵과 inset 맵을 같은 틱에 맞춰 재생한 화면](replays/comparison.gif)

두 전투는 `cautious`, 시드 `2451002100`이다. 이 쌍의 후퇴 비율 감소폭 26.3%p가 48쌍의 중앙값 26.8%p에 가장 가깝다. 73틱에 기본 맵의 모델 Y 좌표는 87.04까지 내려가고, `inset`은 위쪽 경계 `y=88`에서 멈춘다. 123틱에 `inset`의 모델은 24 피해를 받는다. 두 TSV 모두 배포 Sandbox의 `--replay` 검증을 통과했다. [기본 맵 TSV](replays/cautious-2451002100-standard.tsv) · [inset TSV](replays/cautious-2451002100-inset.tsv) · [TSV 열 설명](../../SANDBOX_EPISODE_LOG.md)

## 48개 시드의 맵 비교

두 모델 모두 같은 평가 시드 48개, 상대 AI, 60 Hz 시뮬레이션, 6틱 판단 간격(10 Hz), 3,600틱 한도와 배포 가중치를 사용했다. 기본 맵 96판은 배포 검증 당시의 실행 파일·모델·설정·기록 해시를 대조해 재사용했고, `inset` 96판을 새로 실행했다. 두 실행 조건 파일은 `layout`만 다르며 같은 시드의 시작 위치와 체력이 일치했다. 192판에서 실패·누락·틱 한도 도달은 각각 0건이다. [기본 맵 조건](data/standard-protocol.json) · [inset 조건](data/inset-protocol.json) · [실행 상태](data/run-issues.json)

| 지표 | 기본 맵 `standard` | `inset` |
| --- | ---: | ---: |
| 공격 거리 중앙값 `cautious` / `aggressive` | 186.7 / 82.1 | 161.1 / 82.1 |
| 후퇴 틱 비율 중앙값 `cautious` / `aggressive` | 77.7% / 24.9% | 47.8% / 24.9% |
| `cautious`의 상대 공격 예고 중 사거리 내 체류 | 56.2% (1,403/2,495틱) | 80.5% (3,583/4,452틱) |
| `aggressive`가 `cautious`보다 먼저 접근한 시드 | 37/48 | 37/48 |
| 상대 회복 중 근접 공격이 나온 판 `cautious` / `aggressive` | 0/48 / 48/48 | 0/48 / 48/48 |

공격 거리는 실제 적용된 근접·원거리 공격 직전의 두 캐릭터 중심 거리다. 각 판에서 공격 거리 중앙값과 전체 틱 중 후퇴 비율을 구한 뒤, 맵별로 시드 48개의 중앙값을 냈다. 접근·후퇴는 모델의 실제 이동을 상대 방향 축에 투영해 집계했다. 사거리 내 체류는 `enemy_windup > 0`인 틱 중 거리가 130 이하였던 비율이다. 회복 중 근접 공격은 `enemy_recovery > 0`이고 `applied=melee`인 틱이다.

`cautious`는 두 맵 모두 48/48 시드에서 `aggressive`보다 공격 거리가 길고 후퇴 비율이 높았다. `inset`에서는 `cautious`의 후퇴 비율이 48/48 시드에서 감소했고, 짝지은 변화량의 중앙값은 −26.8%p였다. 전투 상대의 첫 접근은 양쪽 맵 모두 48/48판에서 `aggressive`보다 빨랐다. `aggressive`는 각 맵에서 회복 중 근접 공격 212회를 기록했다. 회복 시작에서 공격까지 중앙값은 45틱(0.75초)이었다. `inset`에서 `aggressive`와 상대는 이동 경계에 닿지 않았고, 맵 헤더를 제외한 틱 기록은 48쌍 모두 일치했다. [전체 집계](data/analysis.json) · [판별 기록](data/episodes.csv) · [같은 시드의 모델 비교](data/model-pairs.csv) · [같은 모델·시드의 맵 비교](data/map-pairs.csv)

## 신경망 구조와 계산량

두 모델은 현재 관측 18개를 받아 은닉층 32개 유닛에서 ReLU를 적용하는 완전연결 MLP다. 선형 출력의 점수가 가장 높은 행동 라벨을 고른다. 입력에는 두 캐릭터의 위치·체력·상대 위치와 거리, 능력 쿨다운, 공격 예고·회복 등 현재 틱의 상태가 들어간다. `cautious`는 화면 기준 이동, `aggressive`는 상대 기준 이동으로 행동 라벨을 해석한다. [Core 순전파 코드](https://github.com/ex-anima/core/blob/93f136b4f05d4cc8cd9f5c0b8899a27883c36c0f/src/model.cpp) · [Core 모델 파일 규격](../../CORE_OFFLINE_BC.md)

| 모델 | 입력 → 은닉 → 출력 | 파라미터 (가중치 + 편향) | 순전파 1회당 MAC | 10 Hz에서 모델 1개당 MAC/초 | `weights.bin` |
| --- | --- | ---: | ---: | ---: | ---: |
| `cautious` | 18 → 32 → 24 | 1,400 (1,344 + 56) | 1,344 | 13,440 | 5,600 B |
| `aggressive` | 18 → 32 → 6 | 806 (768 + 38) | 768 | 7,680 | 3,224 B |

MAC은 두 완전연결 층에서 가중치를 곱해 누적하는 항의 수인 `18×32 + 32×출력 수`다. 편향을 초깃값으로 사용하며 ReLU, 출력 비교, 입출력 처리 비용은 별도로 발생한다. `weights.bin`은 가중치와 편향을 float32로 저장한다. `model.json`을 합친 파일 크기는 각각 6,624 B와 3,874 B다. 배포 ZIP의 `start-visualizer.cmd`에서 두 모델의 연결, 활성과 출력 기여를 확인할 수 있다. [배포 모델 해시와 평가 시드](data/standard-protocol.json)

## v0.1.2 추론 실측

Ryzen 7 7800X3D, Windows x64 빌드 26300, Python 3.10.11에서 배포본 `exanima-infer.exe`를 측정했다. 기본 맵의 첫 네 평가 시드에서 양쪽 모델의 전투별 판단 틱 8개를 뽑아 총 64개 관측을 두 모델에 똑같이 넣었다. 모델별로 새 Core 프로세스에서 128건 예열 후 6,144건을 재는 시행을 세 번 실행했다. [측정 조건과 해시](inference/protocol.json) · [입력 64개](inference/workload.json)

| 모델 | 측정 요청 | JSONL 왕복 p50 / p95 | 시행당 Core CPU 시간 중앙값 | Core 최대 작업 집합 |
| --- | ---: | ---: | ---: | ---: |
| `cautious` | 18,432 | 32.2 / 73.7 µs | 109.4 ms | 5.00 MiB |
| `aggressive` | 18,432 | 25.5 / 64.0 µs | 78.1 ms | 4.96 MiB |

왕복 시간에는 Python 직렬화, 파이프 입출력, Core 추론과 응답 파싱이 포함된다. CPU 시간은 Core 프로세스의 로드·예열·측정 중 사용자 및 커널 시간 합계다. 메모리는 세 시행에서 관측한 Core 프로세스의 최대 작업 집합 중 가장 큰 값이다. 이 표는 고정 관측을 사용한 단일 Core CLI 기준선이며, 전투 리플레이는 별도 실행 기록이다. [요약 JSON](inference/summary.json) · [원시 측정값 JSON.gz](inference/samples.json.gz) · [이전 v0.1.1 Sandbox·개체 수 기준선](../../DEVELOPMENT_STATUS.md#windows-x64-자원-기준선)

## 재현

PowerShell을 이 보고서 폴더에서 열고 `$pkg`를 [v0.1.2 Windows x64 ZIP](https://github.com/ex-anima/docs/releases/download/v0.1.2/ExAnima-v0.1.2-windows-x64.zip)을 푼 폴더로 지정한다. 기존 기록을 재실행해 확인하려면 다음 두 명령을 사용한다.

```powershell
$pkg = 'C:\path\to\ExAnima-v0.1.2-windows-x64'
& "$pkg/bin/exanima-sandbox.exe" --replay './replays/cautious-2451002100-standard.tsv'
& "$pkg/bin/exanima-sandbox.exe" --replay './replays/cautious-2451002100-inset.tsv'
```

전체 시드의 새 리플레이를 만들고 추론을 다시 측정하려면 다음을 실행한다. `core_candidate.py`는 `models/candidate.json`에서 시드를 읽고 새 기록을 만들면서 각 TSV를 검증한다. 측정 스크립트는 생성된 기본 맵 기록에서 앞서 명시한 관측 64개를 추출한다. [측정 스크립트](inference/measure.py)

```powershell
$out = './reproduction-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
foreach ($layout in 'standard', 'inset') {
    python -B "$pkg/source/experiment-suite/core_candidate.py" "$pkg/models" `
        "$pkg/bin/exanima-infer.exe" "$pkg/bin/exanima-sandbox.exe" "$out/$layout" --layout $layout
    if ($LASTEXITCODE -ne 0) { throw "Sandbox run failed for $layout" }
}
python -B ./inference/measure.py $pkg "$out/standard" "$out/inference"
```
