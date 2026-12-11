#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "Core/Types/VehicleTypes.h"
#include "VehicleInteractiveHUD.generated.h"

class AVehicleDemoPlayerController;
class UButton;
class UTextBlock;
class UUniformGridPanel;
class UVerticalBox;

UCLASS()
class VEHICLESIM_API UVehicleInteractiveHUD : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetDemoController(AVehicleDemoPlayerController* InController);

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeConstruct() override;
	virtual void NativeTick(
		const FGeometry& MyGeometry,
		float InDeltaTime) override;

private:
	void BuildLayout();
	UTextBlock* MakeText(
		const FString& Text,
		int32 Size,
		const FLinearColor& Color,
		bool bBold = false);
	UButton* AddButton(
		UVerticalBox* Parent,
		const FString& Label,
		const FLinearColor& Color,
		bool bEnabled = true);
	UButton* AddGridButton(
		UUniformGridPanel* Parent,
		const FString& Label,
		int32 Row,
		int32 Column,
		bool bEnabled);
	void SelectVehicle(FName VehicleId);
	void RefreshHUD();
	void RefreshSceneButtons();
	void RefreshVehicleButtons();
	FString GetSceneDisplayName(FName SceneId) const;
	FString GetVehicleDisplayName(FName VehicleId) const;
	FString GetPartState(EVehiclePartId PartId) const;

	UFUNCTION()
	void HandleSceneS01Clicked();
	UFUNCTION()
	void HandleSceneS02Clicked();
	UFUNCTION()
	void HandleSceneS03Clicked();
	UFUNCTION()
	void HandleSceneS04Clicked();
	UFUNCTION()
	void HandleSceneS05Clicked();
	UFUNCTION()
	void HandleUseSingleClicked();
	UFUNCTION()
	void HandleAddVehicleClicked();
	UFUNCTION()
	void HandleRemoveLastClicked();
	UFUNCTION()
	void HandleCycleVehicleClicked();
	UFUNCTION()
	void HandleResetVehicleClicked();
	UFUNCTION()
	void HandleDoorFlClicked();
	UFUNCTION()
	void HandleDoorFrClicked();
	UFUNCTION()
	void HandleDoorRlClicked();
	UFUNCTION()
	void HandleDoorRrClicked();
	UFUNCTION()
	void HandleHoodClicked();
	UFUNCTION()
	void HandleTrunkClicked();

	UFUNCTION()
	void HandleV01Clicked();
	UFUNCTION()
	void HandleV02Clicked();
	UFUNCTION()
	void HandleV03Clicked();
	UFUNCTION()
	void HandleV04Clicked();
	UFUNCTION()
	void HandleV05Clicked();
	UFUNCTION()
	void HandleV06Clicked();
	UFUNCTION()
	void HandleV07Clicked();
	UFUNCTION()
	void HandleV08Clicked();
	UFUNCTION()
	void HandleV09Clicked();
	UFUNCTION()
	void HandleV10Clicked();

	UPROPERTY(Transient)
	TObjectPtr<AVehicleDemoPlayerController> DemoController;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> SelectedVehicleText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> ActiveRosterText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> StatusText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> TelemetryText;
	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> PartStateText;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<UButton>> VehicleButtons;

	UPROPERTY(Transient)
	TMap<FName, TObjectPtr<UButton>> SceneButtons;

	FName SelectedVehicleId = TEXT("V02");
	float RefreshElapsedSeconds = 0.0f;
};
