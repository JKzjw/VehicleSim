#include "Data/VehicleSceneRegistryDataAsset.h"

#include "Data/SceneProfileDataAsset.h"
#include "Data/VehicleProfileDataAsset.h"

UVehicleProfileDataAsset* UVehicleSceneRegistryDataAsset::FindVehicleProfile(
	FName AssetId,
	FString& OutError)
{
	OutError.Reset();

	if (AssetId.IsNone())
	{
		OutError = TEXT("Vehicle profile lookup requires a non-empty asset ID.");
		return nullptr;
	}

	int32 LoadFailures = 0;
	for (const TSoftObjectPtr<UVehicleProfileDataAsset>& Entry : VehicleProfiles)
	{
		UVehicleProfileDataAsset* Profile = Entry.LoadSynchronous();
		if (!Profile)
		{
			++LoadFailures;
			continue;
		}
		if (Profile->AssetId == AssetId)
		{
			if (!Profile->bEnabled)
			{
				OutError = FString::Printf(
					TEXT("Vehicle profile %s is disabled."),
					*AssetId.ToString());
				return nullptr;
			}
			if (Profile->Status == EVehicleAssetStatus::Blocked)
			{
				OutError = FString::Printf(
					TEXT("Vehicle profile %s is blocked."),
					*AssetId.ToString());
				return nullptr;
			}
			return Profile;
		}
	}

	OutError = LoadFailures > 0
		? FString::Printf(
			TEXT("Vehicle profile %s was not found; %d registry entries failed to load."),
			*AssetId.ToString(),
			LoadFailures)
		: FString::Printf(
			TEXT("Vehicle profile %s is not registered."),
			*AssetId.ToString());
	return nullptr;
}

USceneProfileDataAsset* UVehicleSceneRegistryDataAsset::FindSceneProfile(
	FName SceneId,
	FString& OutError)
{
	OutError.Reset();

	if (SceneId.IsNone())
	{
		OutError = TEXT("Scene profile lookup requires a non-empty scene ID.");
		return nullptr;
	}

	int32 LoadFailures = 0;
	for (const TSoftObjectPtr<USceneProfileDataAsset>& Entry : SceneProfiles)
	{
		USceneProfileDataAsset* Profile = Entry.LoadSynchronous();
		if (!Profile)
		{
			++LoadFailures;
			continue;
		}
		if (Profile->SceneId == SceneId)
		{
			if (!Profile->bEnabled)
			{
				OutError = FString::Printf(
					TEXT("Scene profile %s is disabled."),
					*SceneId.ToString());
				return nullptr;
			}
			if (Profile->Status == EVehicleAssetStatus::Blocked)
			{
				OutError = FString::Printf(
					TEXT("Scene profile %s is blocked."),
					*SceneId.ToString());
				return nullptr;
			}
			return Profile;
		}
	}

	OutError = LoadFailures > 0
		? FString::Printf(
			TEXT("Scene profile %s was not found; %d registry entries failed to load."),
			*SceneId.ToString(),
			LoadFailures)
		: FString::Printf(
			TEXT("Scene profile %s is not registered."),
			*SceneId.ToString());
	return nullptr;
}

bool UVehicleSceneRegistryDataAsset::ValidateRegistry(
	TArray<FString>& OutErrors) const
{
	OutErrors.Reset();

	TSet<FName> VehicleIds;
	for (const TSoftObjectPtr<UVehicleProfileDataAsset>& Entry : VehicleProfiles)
	{
		const UVehicleProfileDataAsset* Profile = Entry.LoadSynchronous();
		if (!Profile)
		{
			OutErrors.Add(TEXT("A vehicle registry entry could not be loaded."));
			continue;
		}
		if (Profile->AssetId.IsNone())
		{
			OutErrors.Add(TEXT("A vehicle registry entry has an empty AssetId."));
		}
		else if (VehicleIds.Contains(Profile->AssetId))
		{
			OutErrors.Add(FString::Printf(
				TEXT("Duplicate vehicle AssetId: %s."),
				*Profile->AssetId.ToString()));
		}
		else
		{
			VehicleIds.Add(Profile->AssetId);
		}
	}

	TSet<FName> SceneIds;
	for (const TSoftObjectPtr<USceneProfileDataAsset>& Entry : SceneProfiles)
	{
		const USceneProfileDataAsset* Profile = Entry.LoadSynchronous();
		if (!Profile)
		{
			OutErrors.Add(TEXT("A scene registry entry could not be loaded."));
			continue;
		}
		if (Profile->SceneId.IsNone())
		{
			OutErrors.Add(TEXT("A scene registry entry has an empty SceneId."));
		}
		else if (SceneIds.Contains(Profile->SceneId))
		{
			OutErrors.Add(FString::Printf(
				TEXT("Duplicate scene SceneId: %s."),
				*Profile->SceneId.ToString()));
		}
		else
		{
			SceneIds.Add(Profile->SceneId);
		}
	}

	return OutErrors.IsEmpty();
}
