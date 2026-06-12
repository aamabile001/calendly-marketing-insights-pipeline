param(
    [string]$Profile = "calendly",
    [string]$Region = "us-east-1",
    [string]$ProjectName = "calendly-mi",
    [string]$Environment = "dev",
    [string]$WebhookSecret = ""
)

$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$Aws = "C:\Program Files\Amazon\AWSCLIV2\aws.exe"

function Assert-LastCommandSucceeded {
    param([string]$StepName)
    if ($LASTEXITCODE -ne 0) {
        throw "$StepName failed with exit code $LASTEXITCODE"
    }
}

$AccountId = (& $Aws sts get-caller-identity --profile $Profile --query Account --output text).Trim()
Assert-LastCommandSucceeded "Read AWS account id"
$DataLakeBucket = "$ProjectName-$AccountId-$Region-$Environment-data".ToLower()
$ArtifactBucket = "$ProjectName-$AccountId-$Region-$Environment-artifacts".ToLower()
$StackName = "$ProjectName-$Environment"

$ExistingArtifactBucket = (& $Aws s3api list-buckets --profile $Profile --query "Buckets[?Name=='$ArtifactBucket'].Name | [0]" --output text).Trim()
if ($ExistingArtifactBucket -eq "None" -or $ExistingArtifactBucket -eq "") {
    & $Aws s3api create-bucket --bucket $ArtifactBucket --region $Region --profile $Profile
    Assert-LastCommandSucceeded "Create artifact bucket"
}

$BuildDir = Join-Path $Root "build"
New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null

$Timestamp = Get-Date -Format "yyyyMMddHHmmss"
$WebhookZip = Join-Path $BuildDir "webhook_lambda_$Timestamp.zip"
$SpendZip = Join-Path $BuildDir "spend_lambda_$Timestamp.zip"

Compress-Archive -Path (Join-Path $Root "src\calendly_pipeline\webhook_lambda.py") -DestinationPath $WebhookZip
Compress-Archive -Path (Join-Path $Root "src\calendly_pipeline\spend_lambda.py") -DestinationPath $SpendZip

$WebhookKey = "lambda/$ProjectName/$Environment/webhook_lambda_$Timestamp.zip"
$SpendKey = "lambda/$ProjectName/$Environment/spend_lambda_$Timestamp.zip"
$GlueScriptKey = "glue/$ProjectName/$Environment/glue_transform_$Timestamp.py"

& $Aws s3 cp $WebhookZip "s3://$ArtifactBucket/$WebhookKey" --profile $Profile --region $Region
Assert-LastCommandSucceeded "Upload webhook Lambda artifact"
& $Aws s3 cp $SpendZip "s3://$ArtifactBucket/$SpendKey" --profile $Profile --region $Region
Assert-LastCommandSucceeded "Upload spend Lambda artifact"
& $Aws s3 cp (Join-Path $Root "scripts\glue_transform.py") "s3://$ArtifactBucket/$GlueScriptKey" --profile $Profile --region $Region
Assert-LastCommandSucceeded "Upload Glue transform script"

& $Aws cloudformation deploy `
    --template-file (Join-Path $Root "infra\cloudformation.yml") `
    --stack-name $StackName `
    --capabilities CAPABILITY_NAMED_IAM `
    --profile $Profile `
    --region $Region `
    --parameter-overrides `
        ProjectName=$ProjectName `
        Environment=$Environment `
        DataLakeBucketName=$DataLakeBucket `
        LambdaArtifactBucketName=$ArtifactBucket `
        WebhookLambdaZipS3Key=$WebhookKey `
        SpendLambdaZipS3Key=$SpendKey `
        GlueScriptS3Key=$GlueScriptKey `
        WebhookSecret=$WebhookSecret
Assert-LastCommandSucceeded "Deploy CloudFormation stack"

& $Aws cloudformation describe-stacks `
    --stack-name $StackName `
    --profile $Profile `
    --region $Region `
    --query "Stacks[0].Outputs" `
    --output table
