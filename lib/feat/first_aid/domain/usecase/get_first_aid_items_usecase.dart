import 'package:dartz/dartz.dart';
import 'package:tamenny/core/error/fuiler.dart';
import 'package:tamenny/feat/first_aid/data/model/first_aid_item_model.dart';
import 'package:tamenny/feat/first_aid/data/repo/first_aid_repo.dart';

/// Use case responsible for loading offline first-aid cases for a language.
class GetFirstAidItemsUseCase {
  const GetFirstAidItemsUseCase(this.firstAidRepo);

  final FirstAidRepo firstAidRepo;

  Future<Either<Failure, List<FirstAidItem>>> call({
    String language = 'ar',
  }) {
    return firstAidRepo.getFirstAidItems(language: language);
  }
}
