# 상대 추격 방향별 v0.1.2 모델 성향 검증

2026-12-06 · Windows x64

v0.1.2 Windows 배포본의 안정형·공격형 모델이 상대 추격 방향 변화에도 기존 전투 성향을 보이는지 확인했다. 배포 기본 맵에서 직접·8방향·4방향 추격을 각각 같은 48개 시드로 실행해 총 288판을 검증했다. 실행 실패, 누락, 분석 검증 실패는 각각 0건이었다. 직접 추격 96판의 결과와 TSV 해시는 보관된 배포 기준과 모두 일치했다.

| 지표 | 직접 추격 | 8방향 추격 | 4방향 추격 |
| --- | ---: | ---: | ---: |
| 기존 성향 기준 통과 | 48/48쌍 | 48/48쌍 | 40/48쌍 |
| 직접 추격에서 통과한 시드의 유지율 | 48/48 (기준) | 48/48 (100%) | 40/48 (83.3%) |
| 안정형 승 / 패 / 틱 한도 | 48 / 0 / 0 | 48 / 0 / 0 | 48 / 0 / 0 |
| 공격형 승 / 패 / 틱 한도 | 48 / 0 / 0 | 48 / 0 / 0 | 40 / 5 / 3 |
| 공격형의 회복 중 근접 적용 구간 | 184/184 | 188/197 | 151/293 |

변형 조건이 48쌍 중 39쌍 이상을 통과하고 직접 추격 통과 시드의 90% 이상을 유지하면 성향 유지로 판정했다. 8방향은 두 기준을 충족했다. 4방향에서는 공격형이 승리를 놓친 8판 모두 공격을 한 번도 적용하지 않았고, 나머지 40쌍에서는 안정형이 더 먼 거리에서 공격했다. 공격형의 4방향 회복 근접 적용률에는 무공격 8판의 회복 131구간이 포함된다. 결과의 적용 범위는 배포 기본 맵과 해당 시드·추격 규칙이다. 사용 모델은 배포 팩 v0.1.1이며, fixed-X 시드 7의 채택 권고 근거는 별도 후보 검증에 있다. [실험 작업 기록](https://app.notion.com/p/42c2b85101c881afaf7cd59430edb213) · [개발 현황](../../DEVELOPMENT_STATUS.md#2026-12-04-공격형-fixed-x-시드-7-후보-검증)

## 재현 절차

1. v0.1.2 Windows x64 ZIP을 새 디렉터리에 푼다. ZIP SHA-256은 `29a5727fecaea99741099450c7a4cad4eacefa7203968e0226e5463f216ac626`이다. `manifest.json`의 Sandbox 소스 기준 커밋은 `9e0397b78746db8ef90d4b0a0fdbb1fbac4301fb`이며 실험은 ZIP에 동봉된 소스 사본을 사용했다. `models/candidate.json`에 배포 모델 해시, 고정 시드 48개, 6틱 판단 간격과 3,600틱 한도가 있다. [v0.1.2 릴리스](https://github.com/ex-anima/docs/releases/tag/v0.1.2)
2. 동봉된 `source/combat-sandbox`를 새 `pursuit-source` 디렉터리에 복사한다. 복사본의 `src/arena.cpp`에 `<cstdlib>`, `<stdexcept>`를 추가하고 아래 함수를 기존 `axis()` 정의 뒤에 넣는다. 상대의 추격 분기에서 `insideArena`가 받는 위치 식을 `s.enemy.position + pursuitDirection(toPlayer) * 2.8f`로 바꾼다. 기본 배치와 시작 위치, 양쪽 체력 100, 60 Hz, 상대 사거리 130, 공격 예고 36틱과 기본 회복 62–74틱을 유지한다.

```cpp
enum class Pursuit { Direct, EightWay, Cardinal };

Vec2 pursuitDirection(Vec2 target) {
    static const Pursuit pursuit = [] {
        const char* setting = std::getenv("EXANIMA_OPPONENT_PURSUIT");
        const std::string_view name = setting ? setting : "";
        if (name.empty() || name == "direct") return Pursuit::Direct;
        if (name == "eight-way") return Pursuit::EightWay;
        if (name == "cardinal") return Pursuit::Cardinal;
        throw std::invalid_argument("Unknown Ex Anima pursuit setting");
    }();
    if (pursuit == Pursuit::EightWay) {
        return unit({static_cast<float>(axis(target.x)), static_cast<float>(axis(target.y))});
    }
    if (pursuit == Pursuit::Cardinal) {
        return std::abs(target.x) >= std::abs(target.y)
            ? Vec2{static_cast<float>(axis(target.x)), 0}
            : Vec2{0, static_cast<float>(axis(target.y))};
    }
    return unit(target);
}
```

3. ZIP을 푼 디렉터리에서 Visual Studio 개발자 PowerShell을 사용해 x64 Release로 빌드한다. 원본 실험은 MSVC 19.50.35722.0, CMake 4.1.1-msvc1 및 Python 3.10.11로 실행했다. `core_candidate.py`는 매니페스트의 두 모델과 48개 시드를 실행하고 동일한 상대 설정에서 `--replay`로 각 TSV를 검증한다.

```powershell
cmake -S .\pursuit-source -B .\pursuit-build -G Ninja -DCMAKE_BUILD_TYPE=Release
if ($LASTEXITCODE) { throw 'CMake configure failed' }
cmake --build .\pursuit-build
if ($LASTEXITCODE) { throw 'Release build failed' }
ctest --test-dir .\pursuit-build -C Release --output-on-failure
if ($LASTEXITCODE) { throw 'CTest failed' }

$output = "pursuit-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
$savedPursuit = $env:EXANIMA_OPPONENT_PURSUIT
try {
    foreach ($condition in 'direct', 'eight-way', 'cardinal') {
        $env:EXANIMA_OPPONENT_PURSUIT = $condition
        python -B .\source\experiment-suite\core_candidate.py .\models .\bin\exanima-infer.exe `
            .\pursuit-build\exanima-sandbox.exe "$output-$condition"
        if ($LASTEXITCODE) { throw "Replay batch failed for $condition" }
    }
} finally {
    $env:EXANIMA_OPPONENT_PURSUIT = $savedPursuit
}
```

4. 각 `summary.json`의 검증 건수가 96이고 `cautious`·`aggressive`에 같은 시드가 모두 있는지 확인한다. 조건별로 `episode-1.tsv`를 시드로 짝짓는다. `applied`가 `melee` 또는 `ranged`인 행에서 입력 전 두 캐릭터 사이의 거리를 구해 중앙값을 비교한다. 안정형은 공격 거리가 더 길고, 근접보다 원거리를 많이 적용하며, 거리 130 밖에서 원거리를 한 번 이상 적용해야 한다. 공격형은 원거리보다 근접을 많이 적용하고, `enemy_recovery > 0`인 틱에서 상대 방향으로 투영한 이동 입력이 양수인 경우와 실제 근접 적용이 각각 한 번 이상 있어야 한다. 회복 중 근접 적용률은 `enemy_recovery > 0`이 연속인 구간 중 `applied=melee`를 포함한 비율이다. 종료로 잘린 구간도 집계에 포함한다. TSV 종료 행으로 승·패·틱 한도를 세고 위 표와 대조한다.

대표 비교 시드는 8방향 `3875114228`, 4방향 `1741797911`이다. 직접 추격과 각 변형에서 동일 시드의 두 모델을 비교할 수 있다. 기록을 Windows 창에서 열 때는 관전 기능이 포함된 Sandbox 빌드를 사용한다. [에피소드 TSV와 관전](../../SANDBOX_EPISODE_LOG.md#windows에서-기록-관전)
