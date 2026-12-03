#include "UI/VehiclePhysicsPanelWidget.h"

#include "Core/Interfaces/VehicleControlInterface.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/Slider.h"
#include "Components/Spacer.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Styling/CoreStyle.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "UnrealClient.h"
#include "Vehicles/VehicleActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogCVehiclePhysicsUI, Log, All);

namespace
{
	const FLinearColor PanelBackground(0.025f, 0.035f, 0.045f, 0.94f);
	const FLinearColor PanelBorder(0.16f, 0.20f, 0.23f, 1.0f);
	const FLinearColor AccentColor(0.16f, 0.72f, 0.82f, 1.0f);
	const FLinearColor PrimaryText(0.92f, 0.95f, 0.96f, 1.0f);
	const FLinearColor SecondaryText(0.58f, 0.66f, 0.70f, 1.0f);

	UTextBlock* MakeText(
		UWidgetTree* Tree,
		const FString& Text,
		int32 Size,
		const FLinearColor& Color,
		bool bBold = false)
	{
		UTextBlock* TextBlock = Tree->ConstructWidget<UTextBlock>();
		TextBlock->SetText(FText::FromString(Text));
		TextBlock->SetFont(FCoreStyle::GetDefaultFontStyle(
			bBold ? TEXT("Bold") : TEXT("Regular"),
			Size));
		TextBlock->SetColorAndOpacity(FSlateColor(Color));
		TextBlock->SetShadowOffset(FVector2D(1.0f, 1.0f));
		TextBlock->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.55f));
		return TextBlock;
	}
}

void UVehiclePhysicsPanelWidget::SetVehicle(AVehicleActor* InVehicle)
{
	Vehicle = InVehicle;
}

void UVehiclePhysicsPanelWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		BuildLayout();
	}
}

void UVehiclePhysicsPanelWidget::NativeConstruct()
{
	Super::NativeConstruct();
	bAutomatedAcceptance = FParse::Param(
		FCommandLine::Get(),
		TEXT("RunCParameterUIAcceptance"));
	ResolveVehicle();
}

void UVehiclePhysicsPanelWidget::BuildLayout()
{
	UCanvasPanel* RootCanvas = WidgetTree->ConstructWidget<UCanvasPanel>();
	WidgetTree->RootWidget = RootCanvas;

	USizeBox* SizeBox = WidgetTree->ConstructWidget<USizeBox>();
	SizeBox->SetWidthOverride(382.0f);
	UCanvasPanelSlot* SizeSlot = RootCanvas->AddChildToCanvas(SizeBox);
	SizeSlot->SetAnchors(FAnchors(1.0f, 0.0f, 1.0f, 0.0f));
	SizeSlot->SetAlignment(FVector2D(1.0f, 0.0f));
	SizeSlot->SetPosition(FVector2D(-24.0f, 24.0f));
	SizeSlot->SetAutoSize(true);

	UBorder* Panel = WidgetTree->ConstructWidget<UBorder>();
	Panel->SetBrushColor(PanelBackground);
	Panel->SetPadding(FMargin(18.0f, 16.0f, 18.0f, 18.0f));
	SizeBox->SetContent(Panel);

	UVerticalBox* Content = WidgetTree->ConstructWidget<UVerticalBox>();
	Panel->SetContent(Content);

	UHorizontalBox* Header = WidgetTree->ConstructWidget<UHorizontalBox>();
	UTextBlock* Title = MakeText(WidgetTree, TEXT("V04 PHYSICS"), 20, PrimaryText, true);
	Header->AddChildToHorizontalBox(Title);
	USpacer* HeaderSpacer = WidgetTree->ConstructWidget<USpacer>();
	HeaderSpacer->SetSize(FVector2D(1.0f, 1.0f));
	UHorizontalBoxSlot* HeaderSpacerSlot = Header->AddChildToHorizontalBox(HeaderSpacer);
	HeaderSpacerSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	UTextBlock* HeaderState = MakeText(WidgetTree, TEXT("LIVE"), 11, AccentColor, true);
	Header->AddChildToHorizontalBox(HeaderState);
	UVerticalBoxSlot* HeaderSlot = Content->AddChildToVerticalBox(Header);
	HeaderSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 10.0f));

	UTextBlock* TelemetryHeader = MakeText(
		WidgetTree,
		TEXT("VEHICLE TELEMETRY"),
		11,
		SecondaryText,
		true);
	Content->AddChildToVerticalBox(TelemetryHeader);
	TelemetryText = MakeText(
		WidgetTree,
		TEXT("Waiting for V04"),
		13,
		PrimaryText);
	UVerticalBoxSlot* TelemetrySlot = Content->AddChildToVerticalBox(TelemetryText);
	TelemetrySlot->SetPadding(FMargin(0.0f, 4.0f, 0.0f, 6.0f));
	AddSeparator(Content);

	AddSectionLabel(Content, TEXT("POWERTRAIN & CHASSIS"));
	MassValueText = AddSliderRow(Content, TEXT("Mass"), 1000.0f, 3500.0f, 2700.0f, 10.0f, MassSlider);
	MassSlider->OnValueChanged.AddDynamic(this, &UVehiclePhysicsPanelWidget::HandleMassChanged);
	TorqueValueText = AddSliderRow(Content, TEXT("Engine torque"), 80.0f, 1000.0f, 420.0f, 5.0f, TorqueSlider);
	TorqueSlider->OnValueChanged.AddDynamic(this, &UVehiclePhysicsPanelWidget::HandleTorqueChanged);
	BrakeValueText = AddSliderRow(Content, TEXT("Brake torque"), 0.0f, 8000.0f, 2200.0f, 25.0f, BrakeSlider);
	BrakeSlider->OnValueChanged.AddDynamic(this, &UVehiclePhysicsPanelWidget::HandleBrakeChanged);
	FrictionValueText = AddSliderRow(Content, TEXT("Tire friction"), 0.1f, 3.0f, 1.8f, 0.05f, FrictionSlider);
	FrictionSlider->OnValueChanged.AddDynamic(this, &UVehiclePhysicsPanelWidget::HandleFrictionChanged);
	SuspensionValueText = AddSliderRow(Content, TEXT("Suspension stiffness"), 80.0f, 1000.0f, 360.0f, 5.0f, SuspensionSlider);
	SuspensionSlider->OnValueChanged.AddDynamic(this, &UVehiclePhysicsPanelWidget::HandleSuspensionChanged);
	AddSeparator(Content);

	StatusText = MakeText(WidgetTree, TEXT("Ready"), 12, SecondaryText);
	UVerticalBoxSlot* StatusSlot = Content->AddChildToVerticalBox(StatusText);
	StatusSlot->SetPadding(FMargin(0.0f, 6.0f, 0.0f, 10.0f));

	ResetButton = WidgetTree->ConstructWidget<UButton>();
	ResetButton->SetBackgroundColor(FLinearColor(0.08f, 0.44f, 0.50f, 1.0f));
	ResetButton->OnClicked.AddDynamic(this, &UVehiclePhysicsPanelWidget::HandleResetClicked);
	UTextBlock* ResetLabel = MakeText(WidgetTree, TEXT("Reset V04"), 13, PrimaryText, true);
	ResetLabel->SetJustification(ETextJustify::Center);
	ResetButton->AddChild(ResetLabel);
	Content->AddChildToVerticalBox(ResetButton);
}

UTextBlock* UVehiclePhysicsPanelWidget::AddSliderRow(
	UVerticalBox* Parent,
	const FString& Label,
	float MinValue,
	float MaxValue,
	float InitialValue,
	float StepSize,
	TObjectPtr<USlider>& OutSlider)
{
	UHorizontalBox* LabelRow = WidgetTree->ConstructWidget<UHorizontalBox>();
	UTextBlock* LabelText = MakeText(WidgetTree, Label, 12, PrimaryText, true);
	LabelRow->AddChildToHorizontalBox(LabelText);
	USpacer* Spacer = WidgetTree->ConstructWidget<USpacer>();
	Spacer->SetSize(FVector2D(1.0f, 1.0f));
	UHorizontalBoxSlot* SpacerSlot = LabelRow->AddChildToHorizontalBox(Spacer);
	SpacerSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	UTextBlock* ValueText = MakeText(WidgetTree, TEXT(""), 12, SecondaryText);
	LabelRow->AddChildToHorizontalBox(ValueText);
	UVerticalBoxSlot* LabelSlot = Parent->AddChildToVerticalBox(LabelRow);
	LabelSlot->SetPadding(FMargin(0.0f, 6.0f, 0.0f, 0.0f));

	USlider* Slider = WidgetTree->ConstructWidget<USlider>();
	Slider->SetMinValue(MinValue);
	Slider->SetMaxValue(MaxValue);
	Slider->SetStepSize(StepSize);
	Slider->SetValue(InitialValue);
	Slider->SetSliderBarColor(FLinearColor(0.22f, 0.28f, 0.31f, 1.0f));
	Slider->SetSliderHandleColor(AccentColor);
	UVerticalBoxSlot* SliderSlot = Parent->AddChildToVerticalBox(Slider);
	SliderSlot->SetPadding(FMargin(0.0f, 2.0f, 0.0f, 1.0f));
	OutSlider = Slider;
	return ValueText;
}

void UVehiclePhysicsPanelWidget::AddSectionLabel(
	UVerticalBox* Parent,
	const FString& Label)
{
	UTextBlock* Section = MakeText(
		WidgetTree,
		Label,
		11,
		SecondaryText,
		true);
	UVerticalBoxSlot* SectionSlot = Parent->AddChildToVerticalBox(Section);
	SectionSlot->SetPadding(FMargin(0.0f, 8.0f, 0.0f, 2.0f));
}

void UVehiclePhysicsPanelWidget::AddSeparator(UVerticalBox* Parent)
{
	UBorder* Separator = WidgetTree->ConstructWidget<UBorder>();
	Separator->SetBrushColor(PanelBorder);
	Separator->SetPadding(FMargin(0.0f, 1.0f));
	UVerticalBoxSlot* SeparatorSlot = Parent->AddChildToVerticalBox(Separator);
	SeparatorSlot->SetPadding(FMargin(0.0f, 8.0f));
}

void UVehiclePhysicsPanelWidget::NativeTick(
	const FGeometry& MyGeometry,
	float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	ResolveVehicle();
	TelemetryRefreshSeconds += InDeltaTime;
	if (TelemetryRefreshSeconds >= 0.15f)
	{
		TelemetryRefreshSeconds = 0.0f;
		RefreshTelemetry();
		RefreshValueLabels();
	}
	if (bAutomatedAcceptance)
	{
		RunAutomatedAcceptance(InDeltaTime);
	}
}

void UVehiclePhysicsPanelWidget::ResolveVehicle()
{
	if (IsValid(Vehicle))
	{
		return;
	}
	UGameInstance* GameInstance = GetGameInstance();
	UVehicleSceneManagerSubsystem* Manager = GameInstance
		? GameInstance->GetSubsystem<UVehicleSceneManagerSubsystem>()
		: nullptr;
	if (Manager)
	{
		const TArray<AVehicleActor*> Vehicles = Manager->GetSpawnedVehicles();
		if (Vehicles.Num() > 0 && IsValid(Vehicles[0]))
		{
			Vehicle = Vehicles[0];
		}
	}
}

void UVehiclePhysicsPanelWidget::RefreshTelemetry()
{
	if (!TelemetryText)
	{
		return;
	}
	if (!IsValid(Vehicle))
	{
		TelemetryText->SetText(FText::FromString(TEXT("Waiting for V04")));
		return;
	}

	const FVehicleTelemetry Telemetry =
		IVehicleControlInterface::Execute_GetVehicleTelemetry(Vehicle);
	const FString Text = FString::Printf(
		TEXT("Speed  %6.1f km/h    Gear  %d\nRPM    %6.0f       Mass  %.0f kg\nFriction %.2f          Impact %.1f km/h"),
		Telemetry.SpeedKmh,
		Telemetry.Gear,
		Telemetry.EngineRpm,
		Telemetry.MassKg,
		Telemetry.CurrentFriction,
		Telemetry.LastImpactSpeedKmh);
	TelemetryText->SetText(FText::FromString(Text));
}

void UVehiclePhysicsPanelWidget::RefreshValueLabels()
{
	if (MassValueText && MassSlider)
	{
		MassValueText->SetText(FText::FromString(FString::Printf(TEXT("%.0f kg"), MassSlider->GetValue())));
	}
	if (TorqueValueText && TorqueSlider)
	{
		TorqueValueText->SetText(FText::FromString(FString::Printf(TEXT("%.0f Nm"), TorqueSlider->GetValue())));
	}
	if (BrakeValueText && BrakeSlider)
	{
		BrakeValueText->SetText(FText::FromString(FString::Printf(TEXT("%.0f Nm"), BrakeSlider->GetValue())));
	}
	if (FrictionValueText && FrictionSlider)
	{
		FrictionValueText->SetText(FText::FromString(FString::Printf(TEXT("%.2f"), FrictionSlider->GetValue())));
	}
	if (SuspensionValueText && SuspensionSlider)
	{
		SuspensionValueText->SetText(FText::FromString(FString::Printf(TEXT("%.0f"), SuspensionSlider->GetValue())));
	}
}

void UVehiclePhysicsPanelWidget::ApplyParameter(
	FName ParameterId,
	float Value,
	const FString& Label)
{
	if (!IsValid(Vehicle))
	{
		ResolveVehicle();
	}
	if (!IsValid(Vehicle))
	{
		if (StatusText)
		{
			StatusText->SetText(FText::FromString(TEXT("No active V04")));
		}
		return;
	}
	IVehicleControlInterface::Execute_SetPhysicsParameter(
		Vehicle,
		ParameterId,
		Value);
	if (StatusText)
	{
		StatusText->SetText(FText::FromString(FString::Printf(
			TEXT("Applied %s  |  %.2f"),
			*Label,
			Value)));
		StatusText->SetColorAndOpacity(FSlateColor(AccentColor));
	}
}

void UVehiclePhysicsPanelWidget::HandleMassChanged(float Value)
{
	ApplyParameter(TEXT("mass_kg"), Value, TEXT("mass"));
	RefreshValueLabels();
}

void UVehiclePhysicsPanelWidget::HandleTorqueChanged(float Value)
{
	ApplyParameter(TEXT("max_engine_torque_nm"), Value, TEXT("engine torque"));
	RefreshValueLabels();
}

void UVehiclePhysicsPanelWidget::HandleBrakeChanged(float Value)
{
	ApplyParameter(TEXT("max_brake_torque_nm"), Value, TEXT("brake torque"));
	RefreshValueLabels();
}

void UVehiclePhysicsPanelWidget::HandleFrictionChanged(float Value)
{
	ApplyParameter(TEXT("tire_friction_front"), Value, TEXT("front friction"));
	ApplyParameter(TEXT("tire_friction_rear"), Value, TEXT("rear friction"));
	RefreshValueLabels();
}

void UVehiclePhysicsPanelWidget::HandleSuspensionChanged(float Value)
{
	ApplyParameter(TEXT("suspension_stiffness_front"), Value, TEXT("front stiffness"));
	ApplyParameter(TEXT("suspension_stiffness_rear"), Value, TEXT("rear stiffness"));
	RefreshValueLabels();
}

void UVehiclePhysicsPanelWidget::HandleResetClicked()
{
	if (!IsValid(Vehicle))
	{
		return;
	}
	IVehicleControlInterface::Execute_ResetVehicle(
		Vehicle,
		Vehicle->GetActorTransform());
	if (StatusText)
	{
		StatusText->SetText(FText::FromString(TEXT("Vehicle reset")));
		StatusText->SetColorAndOpacity(FSlateColor(SecondaryText));
	}
}

void UVehiclePhysicsPanelWidget::RunAutomatedAcceptance(float DeltaSeconds)
{
	AcceptanceElapsedSeconds += DeltaSeconds;
	if (!bAcceptanceStarted
		&& AcceptanceElapsedSeconds >= 1.5f
		&& IsValid(Vehicle))
	{
		bAcceptanceStarted = true;
		MassSlider->SetValue(2100.0f);
		TorqueSlider->SetValue(550.0f);
		BrakeSlider->SetValue(3200.0f);
		FrictionSlider->SetValue(2.2f);
		SuspensionSlider->SetValue(480.0f);
		HandleMassChanged(2100.0f);
		HandleTorqueChanged(550.0f);
		HandleBrakeChanged(3200.0f);
		HandleFrictionChanged(2.2f);
		HandleSuspensionChanged(480.0f);
		RefreshTelemetry();
		RefreshValueLabels();
		ScreenshotCountdown = 1.0f;
	}

	if (bAcceptanceStarted && ScreenshotCountdown > 0.0f)
	{
		ScreenshotCountdown -= DeltaSeconds;
		if (ScreenshotCountdown <= 0.0f)
		{
			FScreenshotRequest::RequestScreenshot(
				TEXT("C_V04ParameterUI"),
				true,
				false);
			const FVehicleTelemetry Telemetry =
				IVehicleControlInterface::Execute_GetVehicleTelemetry(Vehicle);
			const bool bPassed =
				FMath::IsNearlyEqual(Telemetry.MassKg, 2100.0f, 1.0f)
				&& FMath::IsNearlyEqual(Telemetry.CurrentFriction, 2.2f, 0.05f);
			SaveAcceptanceReport(bPassed);
			ScreenshotCountdown = -2.0f;
		}
	}
	else if (bReportSaved)
	{
		ScreenshotCountdown -= DeltaSeconds;
		if (ScreenshotCountdown <= -3.5f)
		{
			if (FParse::Param(
				FCommandLine::Get(),
				TEXT("ExitAfterCParameterUIAcceptance")))
			{
				FPlatformMisc::RequestExit(false);
			}
		}
	}
}

void UVehiclePhysicsPanelWidget::SaveAcceptanceReport(bool bPassed)
{
	bReportSaved = true;
	const FString ReportPath = FPaths::Combine(
		FPaths::ProjectSavedDir(),
		TEXT("UI"),
		TEXT("C_V04ParameterUI.json"));
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(ReportPath), true);
	const FString Report = FString::Printf(
		TEXT("{\n")
		TEXT("  \"status\": \"%s\",\n")
		TEXT("  \"testKind\": \"v04_parameter_ui\",\n")
		TEXT("  \"controls\": 5,\n")
		TEXT("  \"applied\": {\"massKg\": 2100, \"engineTorqueNm\": 550, \"brakeTorqueNm\": 3200, \"tireFriction\": 2.2, \"suspensionStiffness\": 480},\n")
		TEXT("  \"telemetryConfirmed\": %s,\n")
		TEXT("  \"screenshot\": \"C_V04ParameterUI.png\",\n")
		TEXT("  \"screenshotRequested\": true\n")
		TEXT("}\n"),
		bPassed ? TEXT("PASS") : TEXT("FAIL"),
		bPassed ? TEXT("true") : TEXT("false"));
	FFileHelper::SaveStringToFile(Report, *ReportPath);
	UE_LOG(LogCVehiclePhysicsUI, Display,
		TEXT("C_V04_UI: %s report=%s"), bPassed ? TEXT("PASS") : TEXT("FAIL"), *ReportPath);
}
