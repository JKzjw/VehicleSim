#include "Verification/VehicleRuntimePerformanceRunner.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/EngineVersion.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RHIGlobals.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "Vehicles/VehicleActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogVehicleRuntimePerformance, Log, All);

namespace
{
constexpr double PerformanceWarmupSeconds = 20.0;
constexpr double PerformanceMeasurementSeconds = 12.0;
constexpr int32 RequiredViewportWidth = 1920;
constexpr int32 RequiredViewportHeight = 1080;
constexpr int32 MinimumFrameCount = 120;
constexpr double TargetAverageFps = 30.0;

int32 NearestRankIndex(const int32 Count, const double Fraction)
{
	return FMath::Clamp(
		FMath::CeilToInt(static_cast<double>(Count) * Fraction) - 1,
		0,
		Count - 1);
}

FString GetConsoleVariableString(const TCHAR* Name)
{
	if (const IConsoleVariable* Variable =
		IConsoleManager::Get().FindConsoleVariable(Name))
	{
		return Variable->GetString();
	}
	return TEXT("unavailable");
}

bool AlwaysHasFocusForPerformance()
{
	return true;
}
}

AVehicleRuntimePerformanceRunner::AVehicleRuntimePerformanceRunner()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
}

void AVehicleRuntimePerformanceRunner::BeginPlay()
{
	Super::BeginPlay();

	FString ConfiguredVehicleId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CVehicleId="),
		ConfiguredVehicleId);
	TargetVehicleId = ConfiguredVehicleId.IsEmpty()
		? FName(TEXT("V04"))
		: FName(*ConfiguredVehicleId.ToUpper());
	FString ConfiguredSceneId;
	FParse::Value(
		FCommandLine::Get(),
		TEXT("CSceneId="),
		ConfiguredSceneId);
	TargetSceneId = ConfiguredSceneId.IsEmpty()
		? FName(TEXT("S03"))
		: FName(*ConfiguredSceneId.ToUpper());

	if (IConsoleVariable* MaxFps =
		IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS")))
	{
		MaxFps->Set(0.0f, ECVF_SetByGameSetting);
	}
	if (IConsoleVariable* Idle =
		IConsoleManager::Get().FindConsoleVariable(TEXT("t.IdleWhenNotForeground")))
	{
		Idle->Set(0, ECVF_SetByGameSetting);
	}
	if (IConsoleVariable* VSync =
		IConsoleManager::Get().FindConsoleVariable(TEXT("r.VSync")))
	{
		VSync->Set(0, ECVF_SetByGameSetting);
	}
	// Automated sessions may not own a foreground window. Treat this dedicated
	// performance process as focused so engine focus-dependent throttling does
	// not invalidate the measurement.
	FApp::SetHasFocusFunction(&AlwaysHasFocusForPerformance);

	GetWorld()->GetTimerManager().SetTimerForNextTick(
		this,
		&AVehicleRuntimePerformanceRunner::StartScene);
}

void AVehicleRuntimePerformanceRunner::StartScene()
{
	UGameInstance* GameInstance = GetGameInstance();
	UVehicleSceneManagerSubsystem* Manager = GameInstance
		? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
		: nullptr;
	if (!Manager)
	{
		UE_LOG(LogVehicleRuntimePerformance, Error,
			TEXT("VEHICLE_RUNTIME_PERFORMANCE: FAIL missing scene manager scene=%s vehicle=%s"),
			*TargetSceneId.ToString(),
			*TargetVehicleId.ToString());
		FinishSampling();
		return;
	}

	FString Message;
	const TArray<FName> VehicleIds = { TargetVehicleId };
	const EVehicleSceneOperationResult Result =
		Manager->ActivateSceneInCurrentWorld(
			TargetSceneId,
			VehicleIds,
			Message);
	const TArray<class AVehicleActor*> Vehicles =
		Manager->GetSpawnedVehicles();
	bSceneReady =
		Result == EVehicleSceneOperationResult::Success
		&& Vehicles.Num() == 1
		&& IsValid(Vehicles[0]);
	if (!bSceneReady)
	{
		UE_LOG(LogVehicleRuntimePerformance, Error,
			TEXT("VEHICLE_RUNTIME_PERFORMANCE: FAIL scene spawn scene=%s vehicle=%s message=%s"),
			*TargetSceneId.ToString(),
			*TargetVehicleId.ToString(),
			*Message);
		FinishSampling();
		return;
	}

	WarmupStartTime = FPlatformTime::Seconds();
	UE_LOG(LogVehicleRuntimePerformance, Display,
		TEXT("VEHICLE_RUNTIME_PERFORMANCE: START scene=%s vehicle=%s warmup=%.1f measure=%.1f requested=%dx%d"),
		*TargetSceneId.ToString(),
		*TargetVehicleId.ToString(),
		PerformanceWarmupSeconds,
		PerformanceMeasurementSeconds,
		RequiredViewportWidth,
		RequiredViewportHeight);
}

void AVehicleRuntimePerformanceRunner::ProbeViewport()
{
	if (GEngine && GEngine->GameViewport && GEngine->GameViewport->Viewport)
	{
		const FIntPoint Size =
			GEngine->GameViewport->Viewport->GetSizeXY();
		ViewportWidth = Size.X;
		ViewportHeight = Size.Y;
	}
}

void AVehicleRuntimePerformanceRunner::BeginSampling()
{
	ProbeViewport();
	bSampling = true;
	MeasurementStartTime = FPlatformTime::Seconds();
	UE_LOG(LogVehicleRuntimePerformance, Display,
		TEXT("VEHICLE_RUNTIME_PERFORMANCE: SAMPLING scene=%s vehicle=%s viewport=%dx%d gpu=%s"),
		*TargetSceneId.ToString(),
		*TargetVehicleId.ToString(),
		ViewportWidth,
		ViewportHeight,
		*GRHIAdapterName);
}

void AVehicleRuntimePerformanceRunner::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFinished || !bSceneReady)
	{
		return;
	}

	const double Now = FPlatformTime::Seconds();
	ProbeViewport();
	if (!bSampling)
	{
		if (ViewportWidth > 0
			&& ViewportHeight > 0
			&& Now - WarmupStartTime >= PerformanceWarmupSeconds)
		{
			BeginSampling();
		}
		return;
	}

	const double AppDelta = FApp::GetDeltaTime();
	if (AppDelta > 0.0 && AppDelta <= 0.5)
	{
		FrameTimes.Add(AppDelta);
	}
	if (Now - MeasurementStartTime >= PerformanceMeasurementSeconds)
	{
		FinishSampling();
	}
}

void AVehicleRuntimePerformanceRunner::FinishSampling()
{
	if (bFinished)
	{
		return;
	}
	bFinished = true;
	bSampling = false;

	FrameTimes.Sort();
	double TotalSeconds = 0.0;
	for (const double FrameTime : FrameTimes)
	{
		TotalSeconds += FrameTime;
	}

	const bool bViewportVerified =
		ViewportWidth == RequiredViewportWidth
		&& ViewportHeight == RequiredViewportHeight;
	const double AverageFps = TotalSeconds > 0.0
		? static_cast<double>(FrameTimes.Num()) / TotalSeconds
		: 0.0;
	const double P95FrameTime =
		FrameTimes.IsEmpty()
			? 0.0
			: FrameTimes[NearestRankIndex(FrameTimes.Num(), 0.95)];
	const double P99FrameTime =
		FrameTimes.IsEmpty()
			? 0.0
			: FrameTimes[NearestRankIndex(FrameTimes.Num(), 0.99)];
	const double OnePercentLowFps =
		P99FrameTime > 0.0 ? 1.0 / P99FrameTime : 0.0;
	const bool bPassed =
		bSceneReady
		&& bViewportVerified
		&& FrameTimes.Num() >= MinimumFrameCount
		&& AverageFps >= TargetAverageFps;

	const FString VehicleId = TargetVehicleId.ToString();
	const FString SceneId = TargetSceneId.ToString();
	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("Performance"),
		FString::Printf(
			TEXT("C_%s_%s_RuntimePerformance.json"),
			*SceneId,
			*VehicleId));
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);

	const FString GpuName =
		GRHIAdapterName.Replace(TEXT("\""), TEXT("'"));
	const FString RhiName =
		FApp::GetGraphicsRHI().Replace(TEXT("\""), TEXT("'"));
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"scope\": \"%s %s packaged gameplay runtime performance at 1920x1080\",\n")
		TEXT("  \"sceneId\": \"%s\",\n")
		TEXT("  \"vehicleId\": \"%s\",\n")
		TEXT("  \"requestedWidth\": %d,\n")
		TEXT("  \"requestedHeight\": %d,\n")
		TEXT("  \"viewportWidth\": %d,\n")
		TEXT("  \"viewportHeight\": %d,\n")
		TEXT("  \"viewportSizeVerified\": %s,\n")
		TEXT("  \"minimumFrameCount\": %d,\n")
		TEXT("  \"targetAverageFps\": %.1f,\n")
		TEXT("  \"warmupSeconds\": %.1f,\n")
		TEXT("  \"measurementSeconds\": %.6f,\n")
		TEXT("  \"frameCount\": %d,\n")
		TEXT("  \"averageFps\": %.6f,\n")
		TEXT("  \"averageFrameTimeMs\": %.6f,\n")
		TEXT("  \"p95FrameTimeMs\": %.6f,\n")
		TEXT("  \"p99FrameTimeMs\": %.6f,\n")
		TEXT("  \"onePercentLowFps\": %.6f,\n")
		TEXT("  \"minMeasuredFps\": %.6f,\n")
		TEXT("  \"maxMeasuredFps\": %.6f,\n")
		TEXT("  \"gpuAdapter\": \"%s\",\n")
		TEXT("  \"rhi\": \"%s\",\n")
		TEXT("  \"maxFpsCvar\": \"%s\",\n")
		TEXT("  \"idleWhenNotForegroundCvar\": \"%s\",\n")
		TEXT("  \"vsyncCvar\": \"%s\",\n")
		TEXT("  \"screenPercentageCvar\": \"%s\",\n")
		TEXT("  \"engineVersion\": \"%s\"\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		*SceneId,
		*VehicleId,
		*SceneId,
		*VehicleId,
		RequiredViewportWidth,
		RequiredViewportHeight,
		ViewportWidth,
		ViewportHeight,
		bViewportVerified ? TEXT("true") : TEXT("false"),
		MinimumFrameCount,
		TargetAverageFps,
		PerformanceWarmupSeconds,
		TotalSeconds,
		FrameTimes.Num(),
		AverageFps,
		FrameTimes.IsEmpty()
			? 0.0
			: 1000.0 * TotalSeconds / FrameTimes.Num(),
		P95FrameTime * 1000.0,
		P99FrameTime * 1000.0,
		OnePercentLowFps,
		FrameTimes.IsEmpty() ? 0.0 : 1.0 / FrameTimes.Last(),
		FrameTimes.IsEmpty() ? 0.0 : 1.0 / FrameTimes[0],
		*GpuName,
		*RhiName,
		*GetConsoleVariableString(TEXT("t.MaxFPS")),
		*GetConsoleVariableString(TEXT("t.IdleWhenNotForeground")),
		*GetConsoleVariableString(TEXT("r.VSync")),
		*GetConsoleVariableString(TEXT("r.ScreenPercentage")),
		*FEngineVersion::Current().ToString());
	FFileHelper::SaveStringToFile(
		Report,
		*ReportPath,
		FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

	UE_LOG(LogVehicleRuntimePerformance, Display,
		TEXT("C_%s_%s_RUNTIME_PERF=%s avgFps=%.2f onePercentLow=%.2f p95ms=%.2f frames=%d viewport=%dx%d gpu=%s report=%s"),
		*SceneId,
		*VehicleId,
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		AverageFps,
		OnePercentLowFps,
		P95FrameTime * 1000.0,
		FrameTimes.Num(),
		ViewportWidth,
		ViewportHeight,
		*GpuName,
		*ReportPath);

	if (FParse::Param(
		FCommandLine::Get(),
		TEXT("ExitAfterCVehiclePerformanceAcceptance")))
	{
		FPlatformMisc::RequestExit(false);
	}
}
