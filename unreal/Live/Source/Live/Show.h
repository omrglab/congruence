#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/HUD.h"
#include "GameFramework/GameModeBase.h"
#include "Show.generated.h"
class FLink; class UStaticMeshComponent; class UPointLightComponent; class UCameraComponent; class UMaterialParameterCollection;

struct FHead   // one mirror unit as TouchDesigner describes it; metres and degrees, its axes (Z up, unit 1 at the front)
{
    double Pan = 0, Tilt = 0, Speed = 0; float Beam = 0; bool bOn = false; FLinearColor Color, Ring, Drive, Passive; FVector Pos, Out, Hit; float Reach = 0; FString Where;
};

UCLASS() class ALiveShow : public AActor
{
    GENERATED_BODY()
public:
    ALiveShow(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void EndPlay(const EEndPlayReason::Type R) override;
    TArray<FHead> Heads; FVector Laser{0, 0, 7}; FString Status; double Age = 1e9; float Rate = 0; bool bLink = false, bDemo = false, bGuides = false; float House = .12f, Haze = 1.f;
    static FVector ToUE(const FVector& P) { return FVector(P.X, -P.Y, P.Z) * 100; }
private:
    TSharedPtr<FLink> Values, Words; TArray<float> Raw; double LastT = 0, RateT = 0; int32 Shown = 0;
    UPROPERTY() TArray<UStaticMeshComponent*> Base; UPROPERTY() TArray<UStaticMeshComponent*> Yoke; UPROPERTY() TArray<UStaticMeshComponent*> Mirror; UPROPERTY() TArray<UStaticMeshComponent*> Down; UPROPERTY() TArray<UStaticMeshComponent*> Up;
    UPROPERTY() TArray<UPointLightComponent*> RingL; UPROPERTY() TArray<UPointLightComponent*> ArmL; UPROPERTY() TArray<UPointLightComponent*> HitL; UPROPERTY() UMaterialParameterCollection* Room = nullptr; UPROPERTY() UStaticMeshComponent* Box = nullptr;
    UStaticMeshComponent* Mesh(const TCHAR* Name, bool bCollide = false); UPointLightComponent* Lamp(float Radius); void Build(int32 N); void Demo(double T); void Apply(float Dt);
};

UCLASS() class ALivePawn : public APawn
{
    GENERATED_BODY()
public:
    ALivePawn(); virtual void Tick(float Dt) override; virtual void BeginPlay() override; void View(int32 I);
    UPROPERTY() UCameraComponent* Cam; float Speed = 300; int32 Preset = 1;
};

UCLASS() class ALiveHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override; bool bHelp = false, bTable = false, bLabels = false, bStatus = true; float Ms = 8, Worst = 0; double Next = 0; float WorstNow = 0;
};

UCLASS() class ALiveMode : public AGameModeBase { GENERATED_BODY() public: ALiveMode(); virtual void BeginPlay() override; UPROPERTY() ALiveShow* Show = nullptr; };
