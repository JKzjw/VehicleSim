#include "UI/VehicleInteractiveHUD.h"

#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/SizeBox.h"
#include "Components/Spacer.h"
#include "Components/TextBlock.h"
#include "Components/UniformGridPanel.h"
#include "Components/UniformGridSlot.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Core/Interfaces/VehicleControlInterface.h"
#include "Data/VehicleProfileDataAsset.h"
#include "Player/VehicleDemoPlayerController.h"
#include "Styling/CoreStyle.h"
#include "Systems/VehicleSceneManagerSubsystem.h"
#include "Vehicles/VehicleActor.h"
#include "Vehicles/VehiclePartController.h"

namespace
{
	const FLinearColor PanelBackground(0.94f, 0.93f, 0.89f, 0.96f);
	const FLinearColor PanelBorder(0.34f, 0.31f, 0.27f, 1.0f);
	const FLinearColor Accent(0.88f, 0.34f, 0.06f, 1.0f);
	const FLinearColor PrimaryText(0.08f, 0.09f, 0.10f, 1.0f);
	const FLinearColor SecondaryText(0.32f, 0.34f, 0.35f, 1.0f);
	const FLinearColor DisabledText(0.55f, 0.55f, 0.52f, 1.0f);
	const FLinearColor ButtonColor(0.82f, 0.85f, 0.83f, 1.0f);
	const FLinearColor ButtonDisabled(0.72f, 0.72f, 0.69f, 1.0f);
}

void UVehicleInteractiveHUD::SetDemoController(
	AVehicleDemoPlayerController* InController)
{
	DemoController = InController;
	RefreshHUD();
}

void UVehicleInteractiveHUD::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		BuildLayout();
	}
}

void UVehicleInteractiveHUD::NativeConstruct()
{
	Super::NativeConstruct();
	RefreshHUD();
}

UTextBlock* UVehicleInteractiveHUD::MakeText(
	const FString& Text,
	int32 Size,
	const FLinearColor& Color,
	bool bBold)
{
	UTextBlock* Block = WidgetTree->ConstructWidget<UTextBlock>();
	Block->SetText(FText::FromString(Text));
	Block->SetFont(FCoreStyle::GetDefaultFontStyle(
		bBold ? TEXT("Bold") : TEXT("Regular"),
		Size));
	Block->SetColorAndOpacity(FSlateColor(Color));
	Block->SetShadowOffset(FVector2D(0.0f, 1.0f));
	Block->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.16f));
	return Block;
}

UButton* UVehicleInteractiveHUD::AddButton(
	UVerticalBox* Parent,
	const FString& Label,
	const FLinearColor& Color,
	bool bEnabled)
{
	UButton* Button = WidgetTree->ConstructWidget<UButton>();
	Button->SetBackgroundColor(bEnabled ? Color : ButtonDisabled);
	Button->SetIsEnabled(bEnabled);
	UTextBlock* Text = MakeText(
		Label,
		12,
		bEnabled ? PrimaryText : DisabledText,
		true);
	Text->SetJustification(ETextJustify::Center);
	Button->AddChild(Text);
	UVerticalBoxSlot* ButtonSlot = Parent->AddChildToVerticalBox(Button);
	ButtonSlot->SetPadding(FMargin(0.0f, 2.0f));
	return Button;
}

UButton* UVehicleInteractiveHUD::AddGridButton(
	UUniformGridPanel* Parent,
	const FString& Label,
	int32 Row,
	int32 Column,
	bool bEnabled)
{
	UButton* Button = WidgetTree->ConstructWidget<UButton>();
	Button->SetBackgroundColor(bEnabled ? ButtonColor : ButtonDisabled);
	Button->SetIsEnabled(bEnabled);
	UTextBlock* Text = MakeText(
		Label,
		12,
		bEnabled ? PrimaryText : DisabledText,
		true);
	Text->SetJustification(ETextJustify::Center);
	Button->AddChild(Text);
	UUniformGridSlot* GridSlot =
		Parent->AddChildToUniformGrid(Button, Row, Column);
	GridSlot->SetHorizontalAlignment(HAlign_Fill);
	GridSlot->SetVerticalAlignment(VAlign_Fill);
	return Button;
}

void UVehicleInteractiveHUD::BuildLayout()
{
	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>();
	WidgetTree->RootWidget = Root;

	USizeBox* LeftSize = WidgetTree->ConstructWidget<USizeBox>();
	LeftSize->SetWidthOverride(355.0f);
	UCanvasPanelSlot* LeftSlot = Root->AddChildToCanvas(LeftSize);
	LeftSlot->SetAnchors(FAnchors(0.0f, 0.0f, 0.0f, 0.0f));
	LeftSlot->SetPosition(FVector2D(18.0f, 18.0f));
	LeftSlot->SetAutoSize(true);

	UBorder* LeftPanel = WidgetTree->ConstructWidget<UBorder>();
	LeftPanel->SetBrushColor(PanelBackground);
	LeftPanel->SetPadding(FMargin(16.0f, 14.0f));
	LeftSize->SetContent(LeftPanel);
	UVerticalBox* LeftContent = WidgetTree->ConstructWidget<UVerticalBox>();
	LeftPanel->SetContent(LeftContent);

	UHorizontalBox* Header = WidgetTree->ConstructWidget<UHorizontalBox>();
	Header->AddChildToHorizontalBox(
		MakeText(TEXT("VEHICLE FIELD LAB"), 19, PrimaryText, true));
	USpacer* HeaderSpacer = WidgetTree->ConstructWidget<USpacer>();
	HeaderSpacer->SetSize(FVector2D(1.0f, 1.0f));
	UHorizontalBoxSlot* HeaderSpacerSlot =
		Header->AddChildToHorizontalBox(HeaderSpacer);
	HeaderSpacerSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));
	Header->AddChildToHorizontalBox(
		MakeText(TEXT("LIVE"), 11, Accent, true));
	LeftContent->AddChildToVerticalBox(Header);

	LeftContent->AddChildToVerticalBox(
		MakeText(TEXT("01  SCENE SWITCH"), 11, Accent, true));
	SceneButtons.Add(TEXT("S01"), AddButton(
		LeftContent, TEXT("S01 Basement Garage"), ButtonColor, false));
	SceneButtons.Add(TEXT("S02"), AddButton(
		LeftContent, TEXT("S02 London City Road"), ButtonColor, false));
	SceneButtons.Add(TEXT("S03"), AddButton(
		LeftContent, TEXT("S03 Indoor Showroom"), ButtonColor, false));
	SceneButtons.Add(TEXT("S04"), AddButton(
		LeftContent, TEXT("S04 Bridge"), ButtonColor, false));
	SceneButtons.Add(TEXT("S05"), AddButton(
		LeftContent, TEXT("S05 Test Track"), ButtonColor, false));
	SceneButtons[TEXT("S01")]->OnClicked.AddDynamic(
		this,
		&UVehicleInteractiveHUD::HandleSceneS01Clicked);
	SceneButtons[TEXT("S02")]->OnClicked.AddDynamic(
		this,
		&UVehicleInteractiveHUD::HandleSceneS02Clicked);
	SceneButtons[TEXT("S03")]->OnClicked.AddDynamic(
		this,
		&UVehicleInteractiveHUD::HandleSceneS03Clicked);
	SceneButtons[TEXT("S04")]->OnClicked.AddDynamic(
		this,
		&UVehicleInteractiveHUD::HandleSceneS04Clicked);
	SceneButtons[TEXT("S05")]->OnClicked.AddDynamic(
		this,
		&UVehicleInteractiveHUD::HandleSceneS05Clicked);
	LeftContent->AddChildToVerticalBox(
		MakeText(TEXT("02  VEHICLE SELECT"), 11, Accent, true));
	UUniformGridPanel* Grid = WidgetTree->ConstructWidget<UUniformGridPanel>();
	LeftContent->AddChildToVerticalBox(Grid);
	VehicleButtons.Add(TEXT("V01"), AddGridButton(
		Grid, TEXT("V01"), 0, 0, false));
	VehicleButtons.Add(TEXT("V02"), AddGridButton(
		Grid, TEXT("V02"), 0, 1, false));
	VehicleButtons.Add(TEXT("V03"), AddGridButton(
		Grid, TEXT("V03"), 1, 0, false));
	VehicleButtons.Add(TEXT("V04"), AddGridButton(
		Grid, TEXT("V04"), 1, 1, false));
	VehicleButtons.Add(TEXT("V05"), AddGridButton(
		Grid, TEXT("V05"), 2, 0, false));
	VehicleButtons.Add(TEXT("V06"), AddGridButton(
		Grid, TEXT("V06"), 2, 1, false));
	VehicleButtons.Add(TEXT("V07"), AddGridButton(
		Grid, TEXT("V07"), 3, 0, false));
	VehicleButtons.Add(TEXT("V08"), AddGridButton(
		Grid, TEXT("V08"), 3, 1, false));
	VehicleButtons.Add(TEXT("V09"), AddGridButton(
		Grid, TEXT("V09"), 4, 0, false));
	VehicleButtons.Add(TEXT("V10"), AddGridButton(
		Grid, TEXT("V10"), 4, 1, false));
	VehicleButtons[TEXT("V01")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV01Clicked);
	VehicleButtons[TEXT("V02")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV02Clicked);
	VehicleButtons[TEXT("V03")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV03Clicked);
	VehicleButtons[TEXT("V04")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV04Clicked);
	VehicleButtons[TEXT("V05")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV05Clicked);
	VehicleButtons[TEXT("V06")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV06Clicked);
	VehicleButtons[TEXT("V07")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV07Clicked);
	VehicleButtons[TEXT("V08")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV08Clicked);
	VehicleButtons[TEXT("V09")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV09Clicked);
	VehicleButtons[TEXT("V10")]->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleV10Clicked);

	SelectedVehicleText = MakeText(TEXT("Selected: V02"), 12, Accent, true);
	LeftContent->AddChildToVerticalBox(SelectedVehicleText);
	ActiveRosterText = MakeText(TEXT("Active: none"), 11, SecondaryText);
	LeftContent->AddChildToVerticalBox(ActiveRosterText);

	UButton* SingleButton = AddButton(
		LeftContent, TEXT("Switch To Selected Vehicle"), ButtonColor, true);
	SingleButton->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleUseSingleClicked);
	UButton* AddButtonWidget = AddButton(
		LeftContent, TEXT("Add To Scene"), ButtonColor, true);
	AddButtonWidget->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleAddVehicleClicked);
	UButton* RemoveButton = AddButton(
		LeftContent, TEXT("Remove Last"), FLinearColor(0.78f, 0.79f, 0.76f), true);
	RemoveButton->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleRemoveLastClicked);
	UButton* CycleButton = AddButton(
		LeftContent, TEXT("Next Main Vehicle  [Tab]"), ButtonColor, true);
	CycleButton->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleCycleVehicleClicked);

	LeftContent->AddChildToVerticalBox(
		MakeText(TEXT("03  LIVE PARTS"), 11, Accent, true));
	UUniformGridPanel* Parts = WidgetTree->ConstructWidget<UUniformGridPanel>();
	LeftContent->AddChildToVerticalBox(Parts);
	AddGridButton(Parts, TEXT("FL Door [G]"), 0, 0, true)->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleDoorFlClicked);
	AddGridButton(Parts, TEXT("FR Door [H]"), 0, 1, true)->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleDoorFrClicked);
	AddGridButton(Parts, TEXT("RL Door [J]"), 1, 0, true)->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleDoorRlClicked);
	AddGridButton(Parts, TEXT("RR Door [K]"), 1, 1, true)->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleDoorRrClicked);
	AddGridButton(Parts, TEXT("Hood [E]"), 2, 0, true)->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleHoodClicked);
	AddGridButton(Parts, TEXT("Trunk [F]"), 2, 1, true)->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleTrunkClicked);
	LeftContent->AddChildToVerticalBox(MakeText(
		TEXT("Field keys: G/H/J/K doors  |  E Hood  |  F Trunk"),
		9,
		Accent,
		true));

	UButton* ResetButton = AddButton(
		LeftContent, TEXT("Reset Active Vehicle  [R]"), FLinearColor(0.93f, 0.66f, 0.48f), true);
	ResetButton->OnClicked.AddDynamic(
		this, &UVehicleInteractiveHUD::HandleResetVehicleClicked);

	PartStateText = MakeText(TEXT("Parts: closed"), 10, SecondaryText);
	LeftContent->AddChildToVerticalBox(PartStateText);
	StatusText = MakeText(TEXT("Starting..."), 11, SecondaryText);
	LeftContent->AddChildToVerticalBox(StatusText);

	USizeBox* BottomSize = WidgetTree->ConstructWidget<USizeBox>();
	BottomSize->SetWidthOverride(1040.0f);
	UCanvasPanelSlot* BottomSlot = Root->AddChildToCanvas(BottomSize);
	BottomSlot->SetAnchors(FAnchors(0.5f, 1.0f, 0.5f, 1.0f));
	BottomSlot->SetAlignment(FVector2D(0.5f, 1.0f));
	BottomSlot->SetPosition(FVector2D(0.0f, -16.0f));
	BottomSlot->SetAutoSize(true);
	UBorder* BottomPanel = WidgetTree->ConstructWidget<UBorder>();
	BottomPanel->SetBrushColor(PanelBackground);
	BottomPanel->SetPadding(FMargin(14.0f, 10.0f));
	BottomSize->SetContent(BottomPanel);
	UVerticalBox* BottomContent = WidgetTree->ConstructWidget<UVerticalBox>();
	BottomPanel->SetContent(BottomContent);
	TelemetryText = MakeText(
		TEXT("W/S throttle/brake/reverse   A/D steer   Space brake   Tab switch main vehicle"),
		12,
		PrimaryText,
		true);
	BottomContent->AddChildToVerticalBox(TelemetryText);
	BottomContent->AddChildToVerticalBox(MakeText(
		TEXT("Click a vehicle to switch immediately. The switch button retries the current selection."),
		10,
		SecondaryText));
}

void UVehicleInteractiveHUD::SelectVehicle(FName VehicleId)
{
	SelectedVehicleId = VehicleId;
	RefreshHUD();
	if (DemoController && DemoController->IsVehicleAvailable(VehicleId))
	{
		DemoController->UseSingleVehicle(VehicleId);
		RefreshHUD();
	}
}

FString UVehicleInteractiveHUD::GetVehicleDisplayName(FName VehicleId) const
{
	if (VehicleId == TEXT("V01")) return TEXT("V01 Taxicab");
	if (VehicleId == TEXT("V02")) return TEXT("V02 Sedan");
	if (VehicleId == TEXT("V03")) return TEXT("V03 Hatchback");
	if (VehicleId == TEXT("V04")) return TEXT("V04 Pickup");
	if (VehicleId == TEXT("V05")) return TEXT("V05 Sports Car");
	if (VehicleId == TEXT("V06")) return TEXT("V06 MPV");
	if (VehicleId == TEXT("V07")) return TEXT("V07 Wagon");
	if (VehicleId == TEXT("V08")) return TEXT("V08 Compact Car");
	if (VehicleId == TEXT("V09")) return TEXT("V09 Offroad SUV");
	if (VehicleId == TEXT("V10")) return TEXT("V10 Van");
	return VehicleId.ToString();
}

FString UVehicleInteractiveHUD::GetSceneDisplayName(FName SceneId) const
{
	if (SceneId == TEXT("S01")) return TEXT("S01 Basement Garage");
	if (SceneId == TEXT("S02")) return TEXT("S02 London City Road");
	if (SceneId == TEXT("S03")) return TEXT("S03 Indoor Showroom");
	if (SceneId == TEXT("S04")) return TEXT("S04 Bridge");
	if (SceneId == TEXT("S05")) return TEXT("S05 Test Track");
	return SceneId.ToString();
}

FString UVehicleInteractiveHUD::GetPartState(EVehiclePartId PartId) const
{
	if (!DemoController || !DemoController->GetControlledVehicle())
	{
		return TEXT("-");
	}
	const UVehiclePartController* Parts =
		DemoController->GetControlledVehicle()->VehiclePartController;
	if (!Parts || !Parts->HasPart(PartId))
	{
		return TEXT("-");
	}
	return Parts->GetPartTargetValue(PartId) > 0.5f
		? TEXT("OPEN")
		: TEXT("closed");
}

void UVehicleInteractiveHUD::RefreshHUD()
{
	if (DemoController)
	{
		const TArray<FName>& ActiveIds =
			DemoController->GetActiveVehicleIds();
		if (ActiveIds.Num() == 1)
		{
			SelectedVehicleId = ActiveIds[0];
		}
	}
	if (SelectedVehicleText)
	{
		SelectedVehicleText->SetText(FText::FromString(
			FString::Printf(
				TEXT("Selected: %s"),
				*GetVehicleDisplayName(SelectedVehicleId))));
	}
	if (!DemoController)
	{
		return;
	}
	if (ActiveRosterText)
	{
		TArray<FString> Ids;
		for (const FName Id : DemoController->GetActiveVehicleIds())
		{
			Ids.Add(Id.ToString());
		}
		ActiveRosterText->SetText(FText::FromString(
			FString::Printf(
				TEXT("Active: %s"),
				Ids.IsEmpty()
					? TEXT("none")
					: *FString::Join(Ids, TEXT(", ")))));
	}
	if (StatusText)
	{
		StatusText->SetText(FText::FromString(
			DemoController->GetStatusMessage().IsEmpty()
				? TEXT("Ready")
				: DemoController->GetStatusMessage()));
	}
	if (PartStateText)
	{
		PartStateText->SetText(FText::FromString(FString::Printf(
			TEXT("FL %s  FR %s  RL %s  RR %s  Hood %s  Trunk %s"),
			*GetPartState(EVehiclePartId::DoorFl),
			*GetPartState(EVehiclePartId::DoorFr),
			*GetPartState(EVehiclePartId::DoorRl),
			*GetPartState(EVehiclePartId::DoorRr),
			*GetPartState(EVehiclePartId::Hood),
			*GetPartState(EVehiclePartId::Trunk))));
	}
	RefreshSceneButtons();
	RefreshVehicleButtons();
}

void UVehicleInteractiveHUD::RefreshSceneButtons()
{
	for (const TPair<FName, TObjectPtr<UButton>>& Entry : SceneButtons)
	{
		UButton* Button = Entry.Value;
		if (!Button)
		{
			continue;
		}
		const bool bAvailable = DemoController
			&& DemoController->IsSceneAvailable(Entry.Key);
		Button->SetIsEnabled(bAvailable);
		Button->SetBackgroundColor(
			bAvailable ? ButtonColor : ButtonDisabled);
		if (UTextBlock* Label = Cast<UTextBlock>(Button->GetChildAt(0)))
		{
			Label->SetText(FText::FromString(FString::Printf(
				TEXT("%s [%s]"),
				*GetSceneDisplayName(Entry.Key),
				bAvailable ? TEXT("READY") : TEXT("LOCKED"))));
			Label->SetColorAndOpacity(FSlateColor(
				bAvailable ? PrimaryText : DisabledText));
		}
	}
}

void UVehicleInteractiveHUD::RefreshVehicleButtons()
{
	for (const TPair<FName, TObjectPtr<UButton>>& Entry : VehicleButtons)
	{
		UButton* Button = Entry.Value;
		if (!Button)
		{
			continue;
		}
		const bool bAvailable = DemoController
			&& DemoController->IsVehicleAvailable(Entry.Key);
		Button->SetIsEnabled(bAvailable);
		Button->SetBackgroundColor(
			bAvailable ? ButtonColor : ButtonDisabled);
		if (UTextBlock* Label = Cast<UTextBlock>(Button->GetChildAt(0)))
		{
			Label->SetText(FText::FromString(
				bAvailable
					? Entry.Key.ToString()
					: FString::Printf(
						TEXT("%s LOCKED"),
						*Entry.Key.ToString())));
			Label->SetColorAndOpacity(FSlateColor(
				bAvailable ? PrimaryText : DisabledText));
		}
	}
}

void UVehicleInteractiveHUD::NativeTick(
	const FGeometry& MyGeometry,
	float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	RefreshElapsedSeconds += InDeltaTime;
	if (RefreshElapsedSeconds < 0.15f)
	{
		return;
	}
	RefreshElapsedSeconds = 0.0f;

	if (DemoController && DemoController->GetControlledVehicle())
	{
		const FVehicleTelemetry Telemetry =
			IVehicleControlInterface::Execute_GetVehicleTelemetry(
				DemoController->GetControlledVehicle());
		if (TelemetryText)
		{
			TelemetryText->SetText(FText::FromString(FString::Printf(
				TEXT("Speed %.1f km/h   Gear %d   Mass %.0f kg   Friction %.2f   |   W/S drive   A/D steer   Space brake   Tab switch   R reset"),
				Telemetry.SpeedKmh,
				Telemetry.Gear,
				Telemetry.MassKg,
				Telemetry.CurrentFriction)));
		}
	}
	RefreshHUD();
}

void UVehicleInteractiveHUD::HandleSceneS03Clicked()
{
	if (DemoController) DemoController->SwitchScene(TEXT("S03"));
}
void UVehicleInteractiveHUD::HandleSceneS01Clicked()
{
	if (DemoController) DemoController->SwitchScene(TEXT("S01"));
}
void UVehicleInteractiveHUD::HandleSceneS02Clicked()
{
	if (DemoController) DemoController->SwitchScene(TEXT("S02"));
}
void UVehicleInteractiveHUD::HandleSceneS04Clicked()
{
	if (DemoController) DemoController->SwitchScene(TEXT("S04"));
}
void UVehicleInteractiveHUD::HandleSceneS05Clicked()
{
	if (DemoController) DemoController->SwitchScene(TEXT("S05"));
}
void UVehicleInteractiveHUD::HandleUseSingleClicked()
{
	if (DemoController) DemoController->UseSingleVehicle(SelectedVehicleId);
}
void UVehicleInteractiveHUD::HandleAddVehicleClicked()
{
	if (DemoController) DemoController->AddVehicle(SelectedVehicleId);
}
void UVehicleInteractiveHUD::HandleRemoveLastClicked()
{
	if (DemoController) DemoController->RemoveLastVehicle();
}
void UVehicleInteractiveHUD::HandleCycleVehicleClicked()
{
	if (DemoController) DemoController->CycleControlledVehicle();
}
void UVehicleInteractiveHUD::HandleResetVehicleClicked()
{
	if (DemoController) DemoController->ResetControlledVehicle();
}
void UVehicleInteractiveHUD::HandleDoorFlClicked()
{
	if (DemoController) DemoController->TogglePart(EVehiclePartId::DoorFl);
}
void UVehicleInteractiveHUD::HandleDoorFrClicked()
{
	if (DemoController) DemoController->TogglePart(EVehiclePartId::DoorFr);
}
void UVehicleInteractiveHUD::HandleDoorRlClicked()
{
	if (DemoController) DemoController->TogglePart(EVehiclePartId::DoorRl);
}
void UVehicleInteractiveHUD::HandleDoorRrClicked()
{
	if (DemoController) DemoController->TogglePart(EVehiclePartId::DoorRr);
}
void UVehicleInteractiveHUD::HandleHoodClicked()
{
	if (DemoController) DemoController->TogglePart(EVehiclePartId::Hood);
}
void UVehicleInteractiveHUD::HandleTrunkClicked()
{
	if (DemoController) DemoController->TogglePart(EVehiclePartId::Trunk);
}
void UVehicleInteractiveHUD::HandleV01Clicked()
{
	SelectVehicle(TEXT("V01"));
}
void UVehicleInteractiveHUD::HandleV02Clicked()
{
	SelectVehicle(TEXT("V02"));
}
void UVehicleInteractiveHUD::HandleV03Clicked()
{
	SelectVehicle(TEXT("V03"));
}
void UVehicleInteractiveHUD::HandleV04Clicked()
{
	SelectVehicle(TEXT("V04"));
}
void UVehicleInteractiveHUD::HandleV05Clicked()
{
	SelectVehicle(TEXT("V05"));
}
void UVehicleInteractiveHUD::HandleV06Clicked()
{
	SelectVehicle(TEXT("V06"));
}
void UVehicleInteractiveHUD::HandleV07Clicked()
{
	SelectVehicle(TEXT("V07"));
}
void UVehicleInteractiveHUD::HandleV08Clicked()
{
	SelectVehicle(TEXT("V08"));
}
void UVehicleInteractiveHUD::HandleV09Clicked()
{
	SelectVehicle(TEXT("V09"));
}
void UVehicleInteractiveHUD::HandleV10Clicked()
{
	SelectVehicle(TEXT("V10"));
}
