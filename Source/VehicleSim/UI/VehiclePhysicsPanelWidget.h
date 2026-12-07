#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "VehiclePhysicsPanelWidget.generated.h"

class AVehicleActor;
class UButton;
class USlider;
class UTextBlock;
class UVerticalBox;
struct FVehicleTelemetry;

/** Runtime C-owned parameter and telemetry panel for the active vehicle. */
UCLASS()
class VEHICLESIM_API UVehiclePhysicsPanelWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetVehicle(AVehicleActor* InVehicle);

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeConstruct() override;
	virtual void NativeTick(
		const FGeometry& MyGeometry,
		float InDeltaTime) override;

private:
	void BuildLayout();
	UTextBlock* AddSliderRow(
		UVerticalBox* Parent,
		const FString& Label,
		float MinValue,
		float MaxValue,
		float InitialValue,
		float StepSize,
		TObjectPtr<USlider>& OutSlider);
	void AddSectionLabel(UVerticalBox* Parent, const FString& Label);
	void AddSeparator(UVerticalBox* Parent);
	void ResolveVehicle();
	void RefreshVehicleIdentity();
	FString GetVehicleAssetId() const;
	void RefreshTelemetry();
	void RefreshValueLabels();
	void ApplyParameter(FName ParameterId, float Value, const FString& Label);
	void RunAutomatedAcceptance(float DeltaSeconds);
	void SaveAcceptanceReport(
		bool bPassed,
		const FVehicleTelemetry& Telemetry);

	UFUNCTION()
	void HandleMassChanged(float Value);
	UFUNCTION()
	void HandleTorqueChanged(float Value);
	UFUNCTION()
	void HandleBrakeChanged(float Value);
	UFUNCTION()
	void HandleFrictionChanged(float Value);
	UFUNCTION()
	void HandleSuspensionChanged(float Value);
	UFUNCTION()
	void HandleResetClicked();

	UPROPERTY(Transient)
	TObjectPtr<AVehicleActor> Vehicle;

	UPROPERTY(Transient)
	TObjectPtr<USlider> MassSlider;
	UPROPERTY(Transient)
	TObjectPtr<USlider> TorqueSlider;
	UPROPERTY(Transient)
	TObjectPtr<USlider> BrakeSlider;
	UPROPERTY(Transient)
	TObjectPtr<USlider> FrictionSlider;
	UPROPERTY(Transient)
	TObjectPtr<USlider> SuspensionSlider;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> MassValueText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> TorqueValueText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> BrakeValueText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> FrictionValueText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> SuspensionValueText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> TelemetryText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> TitleText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(Transient)
	TObjectPtr<UButton> ResetButton;

	float TelemetryRefreshSeconds = 0.0f;
	float AcceptanceElapsedSeconds = 0.0f;
	float ScreenshotCountdown = -1.0f;
	FTransform AcceptanceVehicleTransform = FTransform::Identity;
	bool bAutomatedAcceptance = false;
	bool bAcceptanceStarted = false;
	bool bAcceptanceVehicleReset = false;
	bool bReportSaved = false;
	FTransform InitialVehicleTransform = FTransform::Identity;
	FTransform AcceptanceVehicleTransform = FTransform::Identity;
};
