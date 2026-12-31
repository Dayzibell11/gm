#pragma once

#include "Characters/AVACharacterBase.h"
#include "AVANpc.generated.h"

/** คนในโรงเรียน (คุยได้) และพลเรือนจำลองในสนามสอบ (อพยพได้) */
UCLASS()
class AAVANpc : public AAVACharacterBase
{
	GENERATED_BODY()

public:
	AAVANpc();
	virtual void Tick(float DeltaTime) override;
	virtual bool ReceiveHit(const FAVAHit& InHit) override { return false; }
	virtual bool IsTargetable() const override { return false; }

	void SetupNpc(const FString& InId, const FString& InName, bool bMinModel, const FLinearColor& HairTint, const FLinearColor& ShirtTint, float Height);
	void SetupCivilian(int32 Index);
	void Evacuate();

	FString Id;
	FString DisplayName;
	bool bCivilian = false;
	bool bTalking = false;
	bool bEvacuated = false;
	float Progress = 0.f;

protected:
	virtual void UpdateBaseAnimation() override;

private:
	float EvacAge = -1.f;
	FRotator Home = FRotator::ZeroRotator;
	bool bHomeSet = false;
};
